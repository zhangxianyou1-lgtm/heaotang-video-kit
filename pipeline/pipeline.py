"""Local talking-head preparation. Codex reviews edit.json before rendering.

No API keys, platform uploads or paid generation are performed by this script.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import uuid
import zipfile
import wave

FPS = 30


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def run(args):
    proc = subprocess.run([str(x) for x in args], capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if proc.returncode:
        raise RuntimeError(f'{args[0]} failed: {proc.stderr[-4000:]}')
    return proc


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format',
                          '-of', 'json', path]).stdout)


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def load_job(path):
    path = Path(path).resolve()
    cfg = read(path)
    def resolve(value):
        p = Path(value)
        return p.resolve() if p.is_absolute() else (path.parent / p).resolve()
    cfg['sources'] = [str(resolve(x)) for x in cfg['sources']]
    if not cfg['sources'] or len(set(cfg['sources'])) != len(cfg['sources']):
        raise ValueError('sources must be a nonempty ordered list without duplicate paths')
    for p in cfg['sources']:
        if not Path(p).is_file():
            raise FileNotFoundError(p)
    cfg['background'] = str(resolve(cfg['background'])) if cfg.get('background') else str(Path(__file__).parent / 'assets/studio-medium.png')
    if not Path(cfg['background']).is_file():
        raise FileNotFoundError(cfg['background'])
    if cfg.get('blur', 'heavy') not in ('medium', 'heavy'):
        raise ValueError('blur must be medium or heavy')
    if cfg.get('green_screen') is not True:
        raise ValueError('This renderer requires verified green-screen footage; use a temporal matting workflow for other footage.')
    if not re.fullmatch(r'0x[0-9a-fA-F]{6}', cfg.get('key_color', '0x5fa557')):
        raise ValueError('Invalid key color')
    for key, default, low, high in [('key_similarity', .055, .001, 1), ('key_blend', .025, 0, 1),
                                  ('foreground_gain', .97, .5, 1.5), ('foreground_offset', 1, -30, 30)]:
        value = float(cfg.get(key, default))
        if not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f'Invalid {key}')
        cfg[key] = value
    if 'tempo' in cfg and 'speed' not in cfg:
        print('Legacy tempo is retired. Defaulting to 1.0. Set job.speed to request a specific speed.', file=sys.stderr)
    cfg['speed'] = float(cfg.get('speed', 1.0))
    if not math.isfinite(cfg['speed']) or cfg['speed'] <= 0:
        raise ValueError('speed must be positive and finite')
    if cfg.get('host_breath_config'):
        cfg['host_breath_config'] = str(resolve(cfg['host_breath_config']))
    work = resolve(cfg.get('work', 'jobs/current'))
    work.mkdir(parents=True, exist_ok=True)
    cfg['script'] = str(resolve(cfg['script'])) if cfg.get('script') else None
    if cfg['script'] and not Path(cfg['script']).is_file():
        raise FileNotFoundError(cfg['script'])
    return cfg, work


def split_sentences(transcript):
    """Use punctuation and ASR segment ends as reviewable source-PTS boundaries."""
    result = []
    for segment in transcript:
        group = []
        for word in segment['words']:
            group.append(word)
            if re.search(r'[。！？.!?][”’」』）)]*$', word['word'].strip()):
                result.append(group)
                group = []
        if group:
            result.append(group)
    return [dict(start=float(g[0]['start']), end=float(g[-1]['end']),
                 text=''.join(w['word'] for w in g)) for g in result]


def transcribe(model, filename, wav):
    import numpy as np
    run(['ffmpeg', '-v', 'error', '-y', '-copyts', '-i', filename, '-vn',
         '-af', 'aresample=16000:async=1:first_pts=0', '-ac', '1', '-ar', '16000', wav])
    with wave.open(str(wav), 'rb') as stream:
        samples = np.frombuffer(stream.readframes(stream.getnframes()), np.int16).astype(np.float32) / 32768.
    segments, _ = model.transcribe(samples, language='zh', beam_size=5, word_timestamps=True,
                                   vad_filter=True, condition_on_previous_text=False)
    return [{'start': s.start, 'end': s.end, 'text': s.text,
             'words': [{'start': w.start, 'end': w.end, 'word': w.word,
                        'probability': w.probability} for w in s.words]} for s in segments]


def prepare(cfg, work):
    if (work / 'edit.json').exists():
        raise FileExistsError('edit.json already exists; use a new work directory to re-prepare')
    options = {}
    annotated = {}
    if cfg.get('host_breath_config'):
        path = Path(cfg['host_breath_config'])
        options = read(path)
        previous_source = None
        for sentence in options.pop('sentences'):
            sentence = dict(sentence)
            filename = str((path.parent / sentence.pop('source')).resolve())
            if filename not in cfg['sources']:
                raise ValueError(f'Unknown source in host_breath_config: {filename}')
            if filename != previous_source and filename in annotated:
                raise ValueError('Reviewed sentences must follow job.sources, with contiguous sentences per source')
            annotated.setdefault(filename, []).append(sentence)
            previous_source = filename
        for anchor in options.get('gesture_anchors', []):
            anchor['source'] = str((path.parent / anchor['source']).resolve())
        if list(annotated) != cfg['sources']:
            raise ValueError('host_breath_config source order must match job.sources')
    model = None
    sources, review = [], []
    for index, filename in enumerate(cfg['sources'], 1):
        print(f'Analyze {index}/{len(cfg["sources"])}: {Path(filename).name}', flush=True)
        info = probe(filename)
        if not any(s['codec_type'] == 'audio' for s in info['streams']):
            raise ValueError(f'No audio: {filename}')
        v = next(s for s in info['streams'] if s['codec_type'] == 'video')
        aspect = v['width'] / v['height']
        if any(abs(int(x.get('rotation', 0))) % 180 == 90 for x in v.get('side_data_list', [])):
            aspect = 1 / aspect
        if abs(aspect - 9 / 16) > .015:
            raise ValueError(f'Confirm reframing for non-9:16 footage: {filename}')
        sha = digest(filename)
        if any(s['sha256'] == sha for s in sources):
            raise ValueError('Duplicate footage by SHA256')
        duration = float(info['format']['duration'])
        supplied = annotated.get(filename, [])
        if supplied and all(s.get('words') for s in supplied):
            transcript = [dict(start=s['start'], end=s['end'], words=s['words'],
                               text=s.get('text', ''.join(w['word'] for w in s['words']))) for s in supplied]
        else:
            if model is None:
                from faster_whisper import WhisperModel
                model = WhisperModel(cfg.get('model', 'large-v3-turbo'), device=cfg.get('device', 'cpu'),
                                     compute_type=cfg.get('compute_type', 'int8'), cpu_threads=6)
            transcript = transcribe(model, filename, work / f'source_{index:03}.wav')
        write(work / f'source_{index:03}.json', transcript)
        sentences = [{k: v for k, v in s.items() if k != 'words'} for s in supplied] or split_sentences(transcript)
        if not sentences:
            raise ValueError(f'No recognized speech: inspect {filename}')
        sources.append(dict(file=filename, sha256=sha, duration=duration, probe=info,
                            keep=[[0, duration]], sentences=sentences, notes='审核原片语句起止、换页、重点停顿与需删的重录。'))
        review.append(f'## Source {index}: {Path(filename).name}\n' + '\n'.join(
            f'{s["start"]:.3f}–{s["end"]:.3f} {s["text"]}' for s in transcript))
        for number, t in enumerate([sentences[0]['start'], duration / 2, sentences[-1]['end']]):
            run(['ffmpeg', '-v', 'error', '-y', '-ss', str(min(t, max(0, duration-.1))), '-i', filename,
                 '-frames:v', '1', '-vf', 'scale=540:960', work / f'source_{index:03}_{number}.jpg'])
    write(work / 'edit.json', dict(reviewed=False, background_reviewed=False, review_notes='',
                                   breath_options=options, sources=sources))
    (work / 'transcript.md').write_text('\n\n'.join(review), encoding='utf-8')
    print(f'Ready for review: {work/"edit.json"}')


def breath_inputs(edit, cfg, work):
    clips = validate_edit(edit, cfg)
    options = dict(edit.get('breath_options', {}))
    sentences, tokens = [], []
    emphasized = set(options.pop('emphasis_after', []))
    ordinal = 0
    for index, source in enumerate(edit['sources'], 1):
        transcript = read(work / f'source_{index:03}.json')
        words = [w for seg in transcript for w in seg['words']]
        candidates = source.get('sentences')
        if candidates is None:  # Read previously reviewed edit.json and its original transcript.
            candidates = split_sentences(transcript)
        ranges = [c for c in clips if c['source_index'] == index]
        for candidate in candidates:
            ordinal += 1
            first = len(sentences)
            for clip in ranges:
                lo = max(candidate['start'], clip['start'])
                hi = min(candidate['end'], clip['end'])
                retained = [w for w in words if lo <= (w['start'] + w['end']) / 2 < hi]
                if not retained:
                    if lo == candidate['start'] and hi == candidate['end']:
                        raise ValueError(f'Retained sentence has no timestamped words at {source["file"]} {lo:.3f}')
                    continue
                sentences.append({**candidate, 'source': source['file'], 'page': candidate.get('page', index),
                                  'start': lo, 'end': hi, 'emphasis_after': False})
                tokens.append(retained)
            if len(sentences) > first:
                sentences[-1]['emphasis_after'] = bool(candidate.get('emphasis_after') or ordinal in emphasized)
    if any(type(i) is not int or not 1 <= i < ordinal for i in emphasized):
        raise ValueError('Invalid emphasis_after sentence position')
    if not sentences:
        raise ValueError('Reviewed edit retains no words; check sentence bounds and keep intervals')
    return {**options,'sentences':sentences}, tokens


def mapped_words(config, tokens, timeline):
    anchors = timeline['speech_knots']
    if len(anchors) != 2 * len(tokens):
        raise ValueError('Cutter sentence knots do not match the reviewed sentences')
    result = []
    for i, (sentence, group) in enumerate(zip(config['sentences'], tokens, strict=True)):
        a, b = anchors[2*i:2*i+2]
        if ((a['edge'], b['edge']) != ('start', 'end') or a['source'] != sentence['source']
                or b['source'] != a['source'] or a['sentence'] != i+1 or b['sentence'] != i+1):
            raise ValueError('Wrong source association in speech knots')
        scale = (b['output_frame'] - a['output_frame']) / (b['source_sec'] - a['source_sec'])
        def map_time(t):
            bounded = min(b['source_sec'], max(a['source_sec'], t))
            return (a['output_frame'] + (bounded - a['source_sec']) * scale) / FPS
        for word in group:
            result.append({**word, 'start': map_time(word['start']), 'end': map_time(word['end'])})
    return result


def validate_edit(edit, cfg):
    if edit.get('reviewed') is not True or edit.get('background_reviewed') is not True or not edit.get('review_notes', '').strip():
        raise ValueError('Codex must inspect speech, joins and background and record review before render')
    if [s['file'] for s in edit['sources']] != cfg['sources']:
        raise ValueError('Source order changed; update/review the job and edit together')
    clips, cursor = [], 0
    for number, source in enumerate(edit['sources'], 1):
        if digest(source['file']) != source['sha256']:
            raise ValueError('Source changed after review')
        previous = 0
        for start, end in source['keep']:
            if not all(math.isfinite(x) for x in (start, end)) or not 0 <= start < end <= source['duration'] + .00001 or start < previous:
                raise ValueError('Invalid, overlapping or reversed keep ranges')
            a, b = round(start * FPS), round(end * FPS)
            if b <= a:
                raise ValueError('Empty or out-of-range frame interval')
            clips.append({'source_index': number, 'file': source['file'], 'start': start,
                          'end': end, 'frames': b - a, 'output_start': cursor / FPS,
                          'output_end': (cursor + b - a) / FPS})
            cursor += b - a; previous = end
        if not source['keep'] and not source.get('notes', '').strip():
            raise ValueError('An omitted source needs a reason')
    if not clips:
        raise ValueError('No retained footage')
    return clips


def render_clip(cfg, clip, target, narration=None):
    duration = clip['frames'] / FPS
    bgblur = 'gblur=sigma=14:steps=3,' if cfg.get('blur', 'heavy') == 'heavy' else ''
    gain, offset = cfg['foreground_gain'], cfg['foreground_offset']
    filt = (
        '[0:v]setpts=PTS-STARTPTS,fps=30,scale=720:1280:flags=lanczos,setsar=1,'
        f'format=yuva444p,chromakey={cfg.get("key_color", "0x5fa557")}:{cfg["key_similarity"]}:{cfg["key_blend"]},'
        'gblur=sigma=0.35:planes=8,format=rgba,despill=green:mix=0.5:expand=0.03,'
        f'lutrgb=r=val*{gain}+{offset}:g=val*{gain}+{offset}:b=val*{gain}+{offset}[fg];'
        '[1:v]scale=720:1280:flags=lanczos,setsar=1,format=yuv444p,' + bgblur +
        'loop=loop=-1:size=1:start=0,setpts=N/(30*TB)[bg];'
        '[bg][fg]overlay=shortest=1:format=auto,scale=1080:1920:flags=lanczos,format=yuv420p[v]')
    inputs = ['-ss', str(clip['start']), '-i', clip['file'], '-framerate', '30', '-i', cfg['background']]
    if narration is None:
        audio = ['-map', '0:a:0', '-c:a', 'pcm_s16le', '-ar', '48000', '-ac', '2']
    else:
        inputs += ['-i', narration]
        audio = ['-map', '2:a:0', '-c:a', 'aac', '-b:a', '192k', '-movie_timescale', '48000',
                 '-video_track_timescale', '30000', '-movflags', '+faststart']
    run(['ffmpeg', '-v', 'error', '-y', '-threads', '2', *inputs,
         '-filter_complex_threads', '1', '-filter_complex', filt, '-map', '[v]', *audio,
         '-t', f'{duration:.9f}', '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast',
         '-crf', '18', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
         '-r', '30', '-fps_mode', 'cfr', target])


def qc(path, expected_frames, work):
    info = probe(path)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    a = next(s for s in info['streams'] if s['codec_type'] == 'audio')
    scan = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path,
                '-vf', 'scale=270:480,freezedetect=n=-60dB:d=0.6,blackdetect=d=0.1:pix_th=0.10:pic_th=0.98',
                '-af', 'silencedetect=noise=-35dB:d=2', '-f', 'null', '-'])
    (work / 'qc.log').write_text(scan.stderr, encoding='utf-8')
    events = [line for line in scan.stderr.splitlines() if re.search(r'freeze_start:|black_start:|silence_start:|error|corrupt|invalid', line, re.I)]
    technical = (int(v.get('nb_frames', 0)) == expected_frames and
                 (v['width'], v['height'], v['r_frame_rate']) == (1080, 1920, '30/1') and
                 abs(float(v['duration']) - float(a['duration'])) < 1/FPS and
                 abs(float(v.get('start_time', 0)) - float(a.get('start_time', 0))) < 1/FPS and not events)
    report = {'technical_pass': technical, 'expected_frames': expected_frames, 'probe': info,
              'events_to_review': events, 'visual_and_listening_review': 'pending'}
    write(work / 'qc.json', report)
    return technical


def render(cfg, work):
    edit = read(work / 'edit.json')
    config, tokens = breath_inputs(edit, cfg, work)
    write(work / 'qc.json', {'technical_pass': False, 'status': 'building'})
    cut_config = work / 'host-breath.json'
    write(cut_config, config)
    cutter = Path(__file__).resolve().parents[1] / 'tools' / 'host_breath_cut.py'
    run([sys.executable, cutter, '--config', cut_config, '--output-dir', work, '--speed', cfg['speed']])
    timeline = read(work / 'timeline.json')
    for key, filename in [('host_sha256', 'original-host.mp4'), ('narration_sha256', 'narration.wav')]:
        if timeline[key] != digest(work / filename):
            raise ValueError(f'Incomplete host render: {filename}')
    final = work / 'base.mp4'
    staged = work / f'.base-{uuid.uuid4().hex}.mp4'
    try:
        render_clip(cfg, dict(file=work / 'original-host.mp4', start=0, frames=timeline['total_frames']),
                    staged, narration=work / 'narration.wav')
        passed = qc(staged, timeline['total_frames'], work)
        if not passed:
            raise ValueError('QC flagged the render. See qc.json.')
        staged.replace(final)
    finally:
        staged.unlink(missing_ok=True)
    write(work / 'words.json', mapped_words(config, tokens, timeline))
    parts = work / 'parts'
    parts.mkdir(exist_ok=True)
    for i, sentence in enumerate(timeline['sentence_windows']):
        for side, t in [('in', sentence['start_sec']), ('out', sentence['end_sec'] - 1/FPS)]:
            run(['ffmpeg', '-v', 'error', '-y', '-ss', str(max(0, t)), '-i', final, '-frames:v', '1',
                 '-vf', 'scale=540:960', parts / f'review_{i:04}_{side}.jpg'])
    note = ('# 后半段制作入口\n\n基准视频：base.mp4；完整基准音频：narration.wav。\n'
            '源到基准片映射：timeline.json；字级时间：words.json（ASR候选，须校对）。\n'
            '先完成 qc.json 的剪点试听和人物/桌面/发丝检查，再读取教程的完整流程与Claude交接技能。\n'
            '本音频已按新剪点拼接；后续动画、字幕、BGM必须以它为基准，不再引用原片时间。\n'
            'Claude任务文字由Codex按内容填写；不能把本提示当作已完成的动画任务包。\n')
    (work / 'NEXT.md').write_text(note, encoding='utf-8')
    with zipfile.ZipFile(work / 'handoff-input.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for name in ('narration.wav', 'words.json', 'speech_knots.json', 'NEXT.md'):
            z.write(work / name, name)
    print(f'Base ready. Technical pass={passed}; visual/listening review still required. Continue from {work / "NEXT.md"}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['prepare', 'preview', 'render'])
    parser.add_argument('job')
    parser.add_argument('--source', type=int, default=1)
    parser.add_argument('--start', type=float, default=2)
    parser.add_argument('--speed', type=float, help='Explicit speech speed for render (default job.speed or 1.0)')
    args = parser.parse_args()
    cfg, work = load_job(args.job)
    if args.speed is not None:
        if args.command != 'render' or not math.isfinite(args.speed) or args.speed <= 0:
            parser.error('--speed needs render and a positive finite value')
        cfg['speed'] = args.speed
    if args.command == 'prepare':
        prepare(cfg, work)
    elif args.command == 'preview':
        if not 1 <= args.source <= len(cfg['sources']) or not math.isfinite(args.start) or args.start < 0:
            raise ValueError('Invalid preview source/start')
        path = cfg['sources'][args.source - 1]
        duration = float(probe(path)['format']['duration'])
        frames = min(90, math.floor((duration - args.start) * FPS))
        if frames < 1:
            raise ValueError('Preview starts beyond source end')
        render_clip(cfg, {'file': path, 'start': args.start, 'frames': frames}, work / 'background-preview.mkv')
    else:
        render(cfg, work)


if __name__ == '__main__':
    main()
