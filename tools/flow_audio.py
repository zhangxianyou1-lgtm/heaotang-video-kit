"""Flow Music BGM selection, loudness measurement and frame-accurate WAV mastering."""
import json
import math
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import tempfile
import wave

from flow_runtime import connector, job_dir, ledger, read_plan, remember_request, request_id, require_vault
from media_ledger import LISTENING_PENDING, MOOD_TAGS, compute_sha256

RATE = 48_000
INSTRUMENTAL = "instrumental, no vocals, no singing, speech-friendly midrange, seamless loop"
TARGET = "loudnorm=I=-16:TP=-1.0:LRA=11"


def _command(args):
    run = subprocess.run([str(x) for x in args], capture_output=True, encoding="utf-8", errors="replace")
    if run.returncode:
        raise RuntimeError(f"{args[0]} exited {run.returncode}: {run.stderr[-2000:]}")
    return run


def loudness(path):
    log = _command(["ffmpeg", "-nostdin", "-nostats", "-hide_banner", "-i", path, "-map", "0:a:0",
                    "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"]).stderr
    summary = log.rsplit("Summary:", 1)[-1]
    integrated = re.search(r"\bI:\s*([-+\d.]+) LUFS", summary)
    peak = re.search(r"\bPeak:\s*([-+\d.]+|-inf) dBFS", summary)
    if not (integrated and peak):
        raise ValueError(f"Cannot read ebur128 summary for {path}")
    return float(integrated[1]), float(peak[1])


def _duration(path):
    result = _command(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                       "stream=duration:format=duration", "-of", "json", path])
    metadata = json.loads(result.stdout)
    streams = metadata.get("streams", [])
    if not streams:
        raise ValueError(f"No audio stream in {path}")
    seconds = float(streams[0].get("duration") or metadata["format"]["duration"])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"Invalid audio duration in {path}")
    return seconds


def _job_copy(source, dest, expected_hash):
    if dest.is_file() and compute_sha256(dest) == expected_hash:
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        tmp = Path(scratch) / dest.name
        shutil.copyfile(source, tmp)
        if compute_sha256(tmp) != expected_hash:
            raise ValueError(f"母库 BGM 与登记 SHA-256 不符：{source}")
        os.replace(tmp, dest)


def run_bgm(episode, mood=MOOD_TAGS[1], model="Lyria 3.5", bpm=96, prompt="", force_new=False,
            max_credits=None, task="bgm", length="90"):
    if mood not in MOOD_TAGS or type(bpm) is not int or not 30 <= bpm <= 300:
        raise ValueError("Invalid BGM mood or tempo (30–300 BPM)")
    folder = job_dir(episode)
    rid = request_id(episode, task)
    receipt = folder / f"music-{rid}.request.json"
    require_vault()
    ledger("budget-report")
    found = ledger("search-bgm", "--mood", mood, "--min-sec", 60, "--vocal-free", "--loopable")
    if not force_new and not receipt.exists():
        pool = Path(found["music_ledger_path"]).resolve().parent
        for row in found["matches"]:
            src = Path(row["resolved_path"]).resolve() if row.get("resolved_path") else None
            if not src or not src.is_relative_to(pool) or not src.is_file():
                continue
            dest = folder / f"bgm-{row['sha256'][:16]}{src.suffix.lower()}"
            _job_copy(src, dest, row["sha256"])
            return {"source": "reused", "file": str(dest), "local_file": str(dest), "files": [str(dest)],
                    "request_id": None, "before": None, "after": None, "credits": 0, "record": row}

    description = prompt.strip() or f"{mood.split('_', 1)[-1]}，适合商业故事口播的克制配乐，避免突出的旋律与拟声。"
    description = description if INSTRUMENTAL in description else description.rstrip(", ") + ", " + INSTRUMENTAL
    payload = dict(request_id=rid, project=episode, output_dir=str(folder), prompt=description,
                   format="wav", instrumental=True, model=model, bpm=bpm, length=str(length))
    if max_credits is not None:
        payload["max_total_credits"] = max_credits
    remember_request(receipt, {"mood": mood, "payload": payload})
    result = connector("run-music", payload)
    if (result.get("phase") != "done" or not result.get("files") or
            any(type(result.get(k)) is not int for k in ("before", "after"))):
        raise RuntimeError(f"音乐任务 {rid} 尚未完成对账，请按原 ID 查询。")
    credits = result["before"] - result["after"]
    if credits < 0:
        raise ValueError("Invalid music credit delta")
    files = [Path(f).resolve() for f in result["files"]]
    master = next((p for p in files if p.suffix.lower() == ".wav" and p.is_file() and p.is_relative_to(folder)), None)
    if master is None:
        raise ValueError(f"任务 {rid} 没有在当期 jobs 目录找到 WAV，请核对原任务。")
    seconds = _duration(master)
    lufs, peak = loudness(master)
    silent = not math.isfinite(peak)
    saved = ledger("ingest-music", "--request-id", rid, "--file", master, "--project", "和奥堂",
                   "--mood", mood, "--bpm", bpm, "--vocal-free", "true", "--loopable", "true",
                   "--model", model, "--duration", seconds, "--lufs", lufs, "--credits", credits,
                   "--prompt", description, "--status", "discarded" if silent else "usable", "--copy-to-vault",
                   "--notes", f"{LISTENING_PENDING}; vocal_free/loopable are generation settings pending listening; "
                   "BPM is the requested tempo.")
    if silent:
        raise ValueError(f"生成母带全静音，已登记废片 {saved['record']['asset_id']}（{credits} 积分）。")
    if saved["record"]["status"] == "discarded":
        raise ValueError(f"听审判废母带 {saved['record']['asset_id']}，原任务已登记。")
    return {"source": "generated", "file": str(master), "local_file": str(master), "files": list(map(str, files)),
            "request_id": rid, "before": result["before"], "after": result["after"], "credits": credits,
            "record": saved["record"], "vault_file": saved["copied_path"],
            "listening_qa": "unverified" if saved["record"]["notes"].partition(";")[0] == LISTENING_PENDING else "approved"}


def _samples(path):
    with wave.open(str(path), "rb") as audio:
        if audio.getframerate() != RATE or audio.getnchannels() != 2:
            raise ValueError(f"Expected 48 kHz stereo PCM: {path}")
        return audio.getnframes()


def _decode(source, dest):
    _command(["ffmpeg", "-nostdin", "-v", "error", "-i", source, "-map", "0:a:0", "-ar", RATE,
              "-ac", 2, "-c:a", "pcm_s24le", dest])
    return _samples(dest)


def _envelope(path):
    # Each entry is the stereo RMS of 0.5 s of decoded audio, including the final partial block.
    filters = ("asetnsamples=n=24000:p=0,astats=metadata=1:reset=1:measure_perchannel=none:"
               "measure_overall=RMS_level,ametadata=print:key=lavfi.astats.Overall.RMS_level")
    log = _command(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-i", path,
                    "-map", "0:a:0", "-af", filters, "-f", "null", "-"]).stderr
    levels = [float(s) for s in re.findall(r"lavfi\.astats\.Overall\.RMS_level=(-inf|[-+]?\d+(?:\.\d+)?)", log)]
    if not levels:
        raise ValueError("Could not measure the BGM loop envelope")
    return levels


def _quiet_edge(blocks):
    # Only a sustained near-silent edge with a clear recovery in the neighbouring passage is trimmed.
    # Leave short pauses, moderate dynamics, and fades extending beyond the inspected region untouched.
    limit = min(24, len(blocks) // 5)
    if limit < 4:
        return 0
    typical = median(blocks[limit:limit + min(limit, 8)])
    if not math.isfinite(typical) or max(blocks[:2]) > min(-45, typical - 20):
        return 0
    for i in range(2, limit):
        if min(blocks[i:i + 2]) >= typical - 5:
            return i
    return 0


def _loop_filter(path, source_samples, target_samples):
    if source_samples < 2:
        raise ValueError("BGM contains fewer than two samples")
    if target_samples <= source_samples:
        return ["[0:a]anull[start]"], None
    levels = _envelope(path)
    block = RATE // 2
    loop_start = _quiet_edge(levels) * block
    loop_end = min(source_samples, (len(levels) - _quiet_edge(levels[::-1])) * block)
    span = loop_end - loop_start
    fade = min(2 * RATE, max(1, span // 4))
    period = span - fade
    intro_end = loop_end - fade
    loops = (target_samples - intro_end + period - 1) // period
    # A full period consists of the tail/head crossfade and the untreated middle of the take.
    return [
        "[0:a]asplit=2[intro][cycle]",
        f"[cycle]atrim=start_sample={loop_start}:end_sample={loop_end},asetpts=N/SR/TB,asplit=2[a][b]",
        f"[a][b]acrossfade=ns={fade}:c1=tri:c2=tri,atrim=start_sample={period}:end_sample={2*period},"
        f"asetpts=N/SR/TB,aloop=loop={loops-1}:size={period}[periods]",
        f"[intro]atrim=end_sample={intro_end},asetpts=N/SR/TB[introcut]",
        "[introcut][periods]concat=n=2:v=0:a=1[start]",
    ], {"source_start_sec": loop_start / RATE, "source_end_sec": loop_end / RATE,
        "first_crossfade_sec": intro_end / RATE, "overlap_sec": fade / RATE}


def mix_audio(bgm, output, plan, narration=None):
    frames = plan.get("total_frames")
    if type(frames) is not int or not 1 <= frames <= 8100:
        raise ValueError("R6.4 total_frames must be an integer between 1 and 8100 at 30 fps.")
    count = frames * 1600
    output = Path(output).resolve()
    if output.suffix.lower() != ".wav" or output in [Path(f).resolve() for f in (bgm, narration) if f]:
        raise ValueError("Specify a separate output WAV file.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".flow-mix-") as scratch:
        tmp = Path(scratch)
        bed = tmp / "bed.wav"
        graph, loop = _loop_filter(bed, _decode(bgm, bed), count)
        fade_in, fade_out = min(28_800, count//3), min(120_000, count//3)
        graph.append(f"[start]atrim=end_sample={count},asetpts=N/SR/TB,afade=t=in:ss=0:ns={fade_in},"
                     f"afade=t=out:ss={count-fade_out}:ns={fade_out}[extended]")
        music = "extended"
        for i, slot in enumerate(plan.get("slots", [])):
            if slot.get("mode") != "B" or not slot.get("has_audio", True):
                continue
            a, b = slot["start_frame"], slot["end_frame"]
            if not (type(a) is int and type(b) is int and 0 <= a < b <= frames):
                raise ValueError("Invalid branding audio interval")
            # Work in frame-sized audio blocks for exact half-open boundaries at 30 fps.
            graph.append(f"[{music}]asetnsamples=n=1600:p=0,volume=0:enable='gte(n,{a})*lt(n,{b})'[mute{i}]")
            music = f"mute{i}"
        inputs = ["-i", bed]
        if narration:
            speech = tmp / "narration.wav"
            if _decode(narration, speech) > count:
                raise ValueError("口播长于 total_frames / 30；请核对排期，避免裁掉台词。")
            inputs += ["-i", speech]
            graph += [f"[1:a]apad=whole_len={count},atrim=end_sample={count},asplit=2[vo][key]",
                      f"[{music}]volume=-14dB,equalizer=f=1800:t=q:w=1.2:g=-3[bed]",
                      "[bed][key]sidechaincompress=threshold=0.02:ratio=4:attack=20:release=300:makeup=1[duck]",
                      "[vo][duck]amix=inputs=2:duration=first:normalize=0[sum]"]
            music = "sum"
        premix = tmp / "premix.wav"
        _command(["ffmpeg", "-nostdin", "-v", "error", *inputs, "-filter_complex", ";".join(graph),
                  "-map", f"[{music}]", "-c:a", "pcm_f32le", premix])
        scan = _command(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", premix, "-af",
                         TARGET + ":print_format=json", "-f", "null", "-"])
        stats, _ = json.JSONDecoder().raw_decode(scan.stderr[scan.stderr.rfind("{"):])
        keys = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
        if not all(math.isfinite(float(stats[k])) for k in keys):
            raise ValueError("混音无法取得有限的综合响度；请检查是否静音或短于 R128 的积分窗口。")
        norm = (TARGET + f":measured_I={stats['input_i']}:measured_TP={stats['input_tp']}"
                f":measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}"
                f":offset={stats['target_offset']}:linear=true,aresample={RATE}")
        master = tmp / "final.wav"
        def render(gain_db):
            _command(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", premix, "-af",
                      f"{norm},volume={gain_db:.3f}dB,apad=whole_len={count},atrim=end_sample={count}",
                      "-ar", RATE, "-ac", 2, "-c:a", "pcm_s24le", master])
            return loudness(master)
        lufs, peak = render(0)
        correction = min(-16 - lufs, -1.1 - peak)  # ebur128's summary rounds to 0.1 dB.
        if math.isfinite(peak) and abs(correction) >= 0.1:
            lufs, peak = render(correction)
        if abs(lufs + 16) > 0.5 or peak > -1 or not math.isfinite(peak) or _samples(master) != count:
            raise ValueError(f"Master did not pass EBU R128 / duration: {lufs} LUFS, {peak} dBTP, {_samples(master)}/{count} samples")
        os.replace(master, output)
    return {"file": str(output), "samples": count, "duration_sec": frames/30,
            "lufs_measured": lufs, "peak_dbtp": peak, "sample_rate": RATE, "loop": loop}


def _bgm_command(args):
    episode = Path(args.plan).resolve().parent.name if args.plan else args.episode
    if args.plan and read_plan(args.plan).get("is_template"):
        raise ValueError("请使用已填写的当期 plan.json。")
    return run_bgm(episode, args.mood, args.model, args.bpm, args.prompt, args.force_new,
                   args.max_credits, args.task, args.length)


def _mix_command(args):
    plan = read_plan(args.plan)
    folder = job_dir(Path(args.plan).resolve().parent.name)
    output = Path(args.output).resolve() if args.output else folder / "master_minus16lufs.wav"
    if not output.is_relative_to(folder):
        raise ValueError("Place the mixed WAV inside the episode jobs directory.")
    return mix_audio(args.bgm, output, plan, args.narration)


def _review_command(args):
    require_vault()
    return ledger("review-music", "--asset-id", args.asset_id, "--verdict", args.verdict, "--note", args.note)


def add_commands(subparsers):
    bgm = subparsers.add_parser("run-bgm", help="Reuse a verified speech-friendly BGM or generate one instrumental take.")
    group = bgm.add_mutually_exclusive_group(required=True)
    group.add_argument("--episode")
    group.add_argument("--plan", type=Path)
    bgm.add_argument("--mood", choices=MOOD_TAGS, default=MOOD_TAGS[1])
    bgm.add_argument("--model", default="Lyria 3.5")
    bgm.add_argument("--bpm", type=int, default=96)
    bgm.add_argument("--length", default="90")
    bgm.add_argument("--prompt", default="")
    bgm.add_argument("--force-new", action="store_true")
    bgm.add_argument("--max-credits", type=int)
    bgm.add_argument("--task", default="bgm", help="Stable music task name within the episode.")
    bgm.set_defaults(handler=_bgm_command)
    review = subparsers.add_parser("review-bgm", help="Record an actual listening verdict for a generated master.")
    review.add_argument("--asset-id", required=True)
    review.add_argument("--verdict", choices=["approved", "discarded"], required=True)
    review.add_argument("--note", required=True, help="Listening observations, including vocals and the loop seam.")
    review.set_defaults(handler=_review_command)
    mix = subparsers.add_parser("mix-master", help="Render and check a frame-accurate 48 kHz stereo WAV.")
    mix.add_argument("--plan", required=True, type=Path)
    mix.add_argument("--bgm", required=True, type=Path)
    mix.add_argument("--narration", type=Path)
    mix.add_argument("--output", type=Path)
    mix.set_defaults(handler=_mix_command)


def self_check(tmp):
    from unittest.mock import patch
    import flow_runtime

    root = Path(tmp) / "audio"
    folder = root / "episode"
    folder.mkdir(parents=True)
    source = folder / "take.wav"
    speech = folder / "voice.wav"
    catalog = root / "vault"
    for dest, hz, seconds in ((source, 440, 2.4), (speech, 220, 4.3)):
        _command(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                  f"sine=f={hz}:r=48000:d={seconds}", "-ac", 2, dest])
    plan = {"total_frames": 203, "slots": []}
    mix = mix_audio(source, folder / "mixed.wav", plan, speech)
    music_only = mix_audio(source, folder / "only.wav",
                          {**plan, "slots": [{"mode": "B", "start_frame": 61, "end_frame": 91}]})
    assert _samples(Path(mix["file"])) == 203*1600 == music_only["samples"]
    assert mix["peak_dbtp"] <= -1 and abs(music_only["lufs_measured"] + 16) <= 0.5
    with wave.open(music_only["file"], "rb") as audio:
        audio.setpos(62*1600)
        assert not any(audio.readframes(28*1600))
    long_take = folder / "long.wav"
    _command(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=330:d=60:r=48000", long_take])
    assert _quiet_edge([-60] + [-18]*39) == _quiet_edge([-30]*5 + [-19]*35) == 0
    tapered = folder / "tapered.wav"
    _command(["ffmpeg", "-v", "error", "-i", long_take, "-t", 27, "-af",
              "afade=t=in:st=1.8:d=1.4,afade=t=out:st=22.8:d=1.5", "-ac", 2, tapered])
    rendered = mix_audio(tapered, folder / "tapered-mix.wav", {"total_frames": 930})
    seam = rendered["loop"]
    assert 1.5 <= seam["source_start_sec"] <= 3.5 and 22 <= seam["source_end_sec"] <= 24.5, seam
    first = int(2 * seam["first_crossfade_sec"])
    blocks = _envelope(rendered["file"])[first-1:first+5]
    assert min(blocks) > max(blocks) - 12, blocks

    def local_ledger(*args):
        return flow_runtime.ledger(*args, "--ledger-dir", catalog)

    def fake_generate(command, payload):
        assert command == "run-music" and payload["instrumental"] and INSTRUMENTAL in payload["prompt"]
        return {"phase": "done", "files": [str(long_take), str(source)], "before": 31, "after": 25}

    with patch(__name__ + ".ledger", local_ledger), patch(__name__ + ".job_dir", return_value=folder), \
            patch(__name__ + ".require_vault"), patch(__name__ + ".connector", side_effect=fake_generate) as create:
        generated = run_bgm("audio-test")
        rerun = run_bgm("audio-test")
        assert generated["record"]["asset_id"] == rerun["record"]["asset_id"]
        assert generated["credits"] == 6 and len(generated["files"]) == 2
        try:
            run_bgm("audio-test", prompt="Changed original request.")
        except ValueError as exc:
            assert "different inputs" in str(exc)
        else:
            raise AssertionError("A conflicting request used the original task ID")
        assert local_ledger("budget-report")["music"]["total_credits_used"] == 6
        # Only the listening-approved fixture may be reused. No new connector call or CSV row.
        search = ("search-bgm", "--min-sec", "60", "--vocal-free", "--loopable")
        assert not local_ledger(*search)["matches"]
        local_ledger("review-music", "--asset-id", generated["record"]["asset_id"], "--verdict", "approved",
                     "--note", "Fixture is a synthesized sine with no vocal track.")
        assert run_bgm("audio-test")["listening_qa"] == "approved"
        calls = create.call_count
        reused = run_bgm("audio-test", task="another")
        assert reused["source"] == "reused" and reused["credits"] == 0 and create.call_count == calls
        assert compute_sha256(Path(reused["file"])) == reused["record"]["sha256"]
    return {"samples": mix["samples"], "narrated_lufs": mix["lufs_measured"], "peak_dbtp": mix["peak_dbtp"],
            "music_only_lufs": music_only["lufs_measured"], "mock_credits": generated["credits"], "reuse": True}
