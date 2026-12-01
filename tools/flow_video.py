"""Generate the Google Flow G slots of an R6.4 plan and archive their verified source clips."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path, PureWindowsPath
import subprocess

import check_r60_plans as plans
from flow_runtime import connector, job_dir, ledger, read_plan, remember_request, request_id, status_account


def add_commands(subparsers):
    for command in ('run-slot', 'run-plan'):
        parser = subparsers.add_parser(command, help='生成并归档指定的 Google-Flow G 槽')
        parser.add_argument('--plan', type=Path, required=command == 'run-plan')
        parser.add_argument('--slot', required=command == 'run-slot')
        parser.add_argument('--episode', help='默认使用 jobs/<期号>/plan.json 的期号目录名')
        parser.add_argument('--model', help='网页上的视频模型名；省略时使用当前可读视频选项')
        parser.add_argument('--resolution', choices=('360p', '720p', '1080p'))
        parser.add_argument('--max-credits', type=int, help='每个镜头的最高报价；省略时使用网页余额作上限')
        if command == 'run-slot':
            parser.add_argument('--prompt', help='独立生成时的中文奇观提示词')
            parser.add_argument('--duration', type=int, help='独立生成时的源素材秒数')
            parser.add_argument('--aspect', choices=plans.VALID_MASTERMIND_ASPECTS)
        parser.set_defaults(handler=run_video)


def _slot_dir(episode, slot):
    if (not slot or slot in ('.', '..') or PureWindowsPath(slot).is_reserved()
            or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in slot) or slot.rstrip(' .') != slot):
        raise ValueError(f'无效槽位名 {slot!r}')
    folder = job_dir(episode)
    out = (folder / 'flow-video' / slot).resolve()
    if not out.is_relative_to(folder.resolve()):
        raise ValueError(f'槽位目录越过本期 jobs 目录 {out}')
    return out


def _source(value, directory):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('参考素材必须是本地文件路径或 asset:<项目素材名>')
    if value.startswith('asset:') and value[6:].strip():
        return value
    path = (directory / value).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    return str(path)


def _scenes(args):
    if args.plan:
        if any(getattr(args, key, None) is not None for key in ('prompt', 'aspect', 'duration')):
            raise ValueError('使用 --plan 时从方案读取提示词、画幅和源素材秒数')
        plan = read_plan(args.plan)
        if plan.get('is_template'):
            raise ValueError('请选择填写完成的本期 plan.json；当前文件是模板')
        plans.validate(plan)
        plans.validate_g_prompts(plan)
        plans.validate_sfx(plan)
        episode = args.episode or args.plan.resolve().parent.name
        aspect = plan.get('aspect_ratio', '16:9' if plan.get('track') == 'mastermind_desk' else '9:16')
        slots = [s for s in plan['slots'] if s['mode'] == 'G' and s.get('generation_model') == 'Google-Flow'
                 and (args.slot is None or s['task_id'] == args.slot)]
    else:
        if not args.episode or not args.prompt or args.duration is None:
            raise ValueError('独立镜头需要 --episode、--slot、--duration 和 --prompt')
        if (len(plans.CJK_RE.findall(args.prompt)) < 200
                or any(word in args.prompt for word in plans.STALE_TERMS + plans.PROMPT_POLLUTION + plans.VIDEO_STATIC_LOCK_POLLUTION)):
            raise ValueError('单条 G 镜头须符合 R6.4 提示词门禁（≥200 纯中文字、零工程词与零静帧锁死词）')
        episode, aspect = args.episode, args.aspect or '9:16'
        slots = [dict(task_id=args.slot, generation_seconds=args.duration, video_prompt=args.prompt)]
    if args.slot is not None and not slots:
        raise ValueError(f'{args.slot} 不属于本方案的 Google-Flow G 槽')
    scenes = {}
    for s in slots:
        key = s['task_id']
        _slot_dir(episode, key)
        duration = s['generation_seconds']
        if type(duration) != int or not 3 <= duration <= 15:
            raise ValueError(f'{key}: 不支持的源素材秒数 {duration}')
        prompt = (s.get('video_prompt') or '').strip()
        if not prompt:
            raise ValueError(f'{key}: 缺少纯动态 video_prompt（严禁将首尾静帧提示词拼入视频提示词）')
        spec = dict(prompt=prompt, duration=duration, aspect_ratio=aspect,
                    resolution=args.resolution or s.get('resolution', '720p'),
                    model=args.model or s.get('flow_model'),
                    max_credits=args.max_credits if args.max_credits is not None else s.get('max_credits'))
        if spec['resolution'] not in ('360p', '720p', '1080p') or aspect not in plans.VALID_MASTERMIND_ASPECTS:
            raise ValueError(f'{key}: 不支持的分辨率或画幅 {spec["resolution"]} / {aspect}')
        if spec['max_credits'] is not None and (type(spec['max_credits']) != int or spec['max_credits'] < 0):
            raise ValueError(f'{key}: 积分上限必须是非负整数')
        if args.plan:
            for field in ('first_frame', 'last_frame'):
                if s.get(field):
                    spec[field] = _source(s[field], args.plan.resolve().parent)
            if s.get('reference_images'):
                if len(s['reference_images']) > 3 or 'first_frame' in spec or 'last_frame' in spec:
                    raise ValueError(f'{key}: 最多三张参考素材，与首尾帧二选一')
                spec['reference_images'] = [_source(x, args.plan.resolve().parent) for x in s['reference_images']]
        if key in scenes and scenes[key] != spec:
            raise ValueError(f'{key}: 重复的 task_id 对应了不同的生成指令')
        scenes[key] = spec
    return episode, scenes


def probe_video(path):
    cmd = ['ffprobe', '-v', 'error', '-select_streams', 'V:0', '-show_streams', '-of', 'json', str(path)]
    streams = json.loads(subprocess.check_output(cmd, encoding='utf-8'))['streams']
    if not streams:
        raise ValueError(f'文件中无活动视频轨 {path}')
    stream = streams[0]
    width, height = stream['width'], stream['height']
    dar = stream.get('display_aspect_ratio')
    sar = stream.get('sample_aspect_ratio', '1:1')
    if sar in ('N/A', '0:1'):
        sar = '1:1'
    ratio = (Fraction(dar.replace(':', '/')) if dar and dar not in ('N/A', '0:1')
             else Fraction(width, height) * Fraction(sar.replace(':', '/')))
    rotation = next((s['rotation'] for s in stream.get('side_data_list', []) if 'rotation' in s), 0)
    if abs(rotation) % 180 == 90:
        width, height, ratio = height, width, 1 / ratio
    if stream.get('duration_ts') is not None and stream.get('time_base'):
        duration = float(int(stream['duration_ts']) * Fraction(stream['time_base']))
    else:
        duration = float(stream['duration'])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f'视频轨没有可核验的时长 {path}')
    rate = stream.get('avg_frame_rate')
    fps = float(Fraction(rate)) if rate and rate != '0/0' else None
    return dict(width=width, height=height, aspect_ratio=f'{ratio.numerator}:{ratio.denominator}',
                duration_sec=duration, avg_frame_rate=rate, fps=fps)


def _run_slot(episode, slot, spec):
    output = _slot_dir(episode, slot)
    saved = output / 'request.json'
    original = json.loads(saved.read_text(encoding='utf-8-sig')) if saved.is_file() else {}
    payload = dict(spec, request_id=request_id(episode, slot), project=episode, output_dir=str(output))
    for key in ('model', 'max_credits'):
        if payload[key] is None:
            payload[key] = original.get(key)
    if payload['model'] is None or payload['max_credits'] is None:
        state = status_account('video')
        if payload['model'] is None:
            models = state.get('visible_models') or []
            selected = state.get('selected_model')
            if 'Omni 1.2 Flash' in models:
                payload['model'] = 'Omni 1.2 Flash'
            else:
                payload['model'] = selected if selected and selected in models else next(iter(models), None)
            if not payload['model']:
                raise ValueError('无法从网页确认视频模型；核实项目内的模型后使用 --model')
        if payload['max_credits'] is None:
            payload['max_credits'] = state['credits']
    if type(payload['max_credits']) is not int or payload['max_credits'] < 0:
        raise ValueError('无法确认视频积分上限或网页余额')
    is_veo31 = str(payload.get('model') or '').lower().startswith('veo 3.1')
    payload = remember_request(saved, payload)
    wire_payload = dict(payload)
    if is_veo31:
        # Veo 3.1 models in Google Flow render fixed 8s and may omit Length/resolution radio controls in UI
        wire_payload.pop('duration', None)
        wire_payload.pop('resolution', None)
    receipt = connector('run-video', wire_payload)
    before, after = receipt['before'], receipt['after']
    videos = [Path(v).resolve() for v in receipt['files'] if Path(v).suffix.lower() in ('.mp4', '.mov', '.webm', '.mkv')]
    if len(videos) != 1 or not videos[0].is_relative_to(output) or not videos[0].is_file():
        raise ValueError(f'原请求 {payload["request_id"]} 未返回槽位目录中的唯一视频文件')
    file = videos[0]
    media = probe_video(file)
    short = min(media['width'], media['height'])
    pixel_ratio = Fraction(media['width'], media['height'])
    short_ok = (short >= int(spec['resolution'][:-1])) if is_veo31 else (short == int(spec['resolution'][:-1]))
    dur_ok = (media['duration_sec'] >= spec['duration'] - (1 / 30 + 1e-6)) if is_veo31 else (
        abs(media['duration_sec'] - spec['duration']) <= 1 / 30 + 1e-6
    )
    ok = (short_ok and media['aspect_ratio'] == spec['aspect_ratio']
          and pixel_ratio == Fraction(spec['aspect_ratio'].replace(':', '/'))
          and dur_ok)
    status = 'usable' if ok else 'discarded'
    archive = ledger('ingest-video', '--file', file, '--project', '和奥堂', '--episode', episode,
                     '--slot', slot, '--model', payload['model'], '--resolution', f'{short}p',
                     '--aspect', media['aspect_ratio'], '--duration', media['duration_sec'], '--credits', before - after,
                     '--retries', 0, '--prompt', payload['prompt'], '--status', status, '--copy-to-vault',
                     '--request-id', payload['request_id'])
    if not ok:
        raise ValueError(f'{slot}: ffprobe 验收失败，源文件已按 discarded 记账。'
                         f'目标 {spec["resolution"]} {spec["aspect_ratio"]} {spec["duration"]}s，实测 {media}，原文件 {file}')
    return dict(slot=slot, request_id=payload['request_id'], file=str(file), media=media,
                credits_spent=before - after, before=before, after=after, model=payload['model'], archive=archive)


def run_video(args):
    episode, scenes = _scenes(args)
    return {'episode': episode, 'slots': [_run_slot(episode, slot, spec) for slot, spec in scenes.items()]}


def self_check(tmp: Path):
    from unittest.mock import patch
    import sys
    import flow_runtime

    tmp = Path(tmp) / 'video'
    tmp.mkdir(parents=True)
    parser = argparse.ArgumentParser()
    add_commands(parser.add_subparsers(required=True))
    first_phrase = '首帧长桌一端陈列主体对象并保留充足前方空间。' * 12
    phrase = '斜照晨光沿木面推进使主体由近向远依次发生连续状态变化。' * 10
    g = dict(task_id='G01', mode='G', generation_model='Google-Flow', generation_seconds=4,
             quote='状态连续演进', action='单向连续变化', visual_thesis='前后状态对照', first_frame_prompt=first_phrase,
             video_prompt=phrase)
    plan_path = tmp / 'EP试验' / 'plan.json'
    plan_path.parent.mkdir()
    plan = dict(track='mastermind_desk', aspect_ratio='4:3', total_frames=960, timing_basis='estimated',
                slots=[dict(task_id='R01', mode='R', start_frame=0, end_frame=720, quote='实机', action='实机'),
                       dict(g, start_frame=720, end_frame=780), dict(g, start_frame=780, end_frame=840),
                       dict(g, task_id='G02', start_frame=840, end_frame=960, generation_model='MiniMax-H3')])
    plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding='utf-8')
    calls = []

    def fake_video(command, payload):
        assert command == 'run-video'
        assert payload['prompt'] == phrase and '首帧长桌' not in payload['prompt']
        file = Path(payload['output_dir']) / 'clip.mp4'
        if not file.exists():
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=480x360:r=30:d=4',
                            '-c:v', 'libx264', '-preset', 'ultrafast', str(file)], check=True)
            calls.append(payload['request_id'])
        return dict(id=payload['request_id'], kind='video', phase='done', files=[str(file)],
                    before=300, after=282, credits_spent=18)

    module = sys.modules[__name__]
    common = ['--plan', str(plan_path), '--resolution', '360p']
    state = dict(visible_models=['仅测试'], selected_model='仅测试', credits=300)
    with (patch.object(flow_runtime, 'JOBS', tmp / 'jobs'),
          patch.object(module, 'connector', fake_video),
          patch.object(module, 'status_account', return_value=state) as account,
          patch.object(module, 'ledger', side_effect=lambda *opts: flow_runtime.ledger(*opts, '--ledger-dir', tmp / 'vault'))):
        result = run_video(parser.parse_args(['run-plan', *common]))['slots']
        assert len(result) == 1 and result[0]['slot'] == 'G01' and result[0]['media']['duration_sec'] == 4
        assert result[0]['media']['aspect_ratio'] == '4:3' and result[0]['credits_spent'] == 18
        assert Path(result[0]['archive']['copied_path']).is_file()
        account.side_effect = AssertionError('取回原请求无需在线选择型号')
        repeated = run_video(parser.parse_args(['run-slot', *common, '--slot', 'G01']))['slots'][0]
        assert repeated['archive']['record']['asset_id'] == result[0]['archive']['record']['asset_id'] and len(calls) == 1
        bad = parser.parse_args(['run-slot', '--episode', 'EP试验', '--slot', 'PROBE_BAD', '--prompt', phrase,
                                 '--aspect', '9:16', '--duration', '4', '--resolution', '360p',
                                 '--model', '仅测试', '--max-credits', '18'])
        try:
            run_video(bad)
        except ValueError as error:
            assert 'discarded' in str(error)
        else:
            raise AssertionError('应当拒绝尺寸错误的源片')
    return {'google_flow_slots': 1, 'rerun_same_asset': True, 'wrong_geometry_discarded': True}
