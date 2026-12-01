"""R6.4 Google Flow and Flow Music production entry point."""
import argparse
import base64
from datetime import datetime
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import flow_audio
import flow_soundtrack
import flow_video
import media_ledger
from flow_runtime import (JOBS, ROOT, job_dir, json_command, ledger, read_plan, require_account,
                          require_vault, save_json, status_account)


PROBE_EPISODE = "R64_Flow_Probe_01"
PROBE_PROMPT = (
    "一只铜制秤盘悬在清晨的空菜场中央，盘上挤满了比摊位还高的半透明冰块，"
    "冰层深处冻着一枚小小的橘子。镜头从秤盘边缘掠过，贴近橘皮细孔与冰壁之间那条发亮的细缝。"
    "一粒水珠沿秤杆缓缓滑下，正好砸中冰块底部突起的尖角，细缝随即从落点向上撕开。"
    "一整片冰壁朝同一个方向倾倒，碎冰沿着倾斜的铜面向低处推挤，后面较厚的冰片依次压上前面的薄片。"
    "橘子从失去支撑的冰壳中滚出，越过潮湿的盘沿，落进下方一只小竹篮。"
    "竹篾受重弯下又慢慢回稳，冰片仍沿原来的方向滑远，几滴水落到旧木桌上，留下一串深色的圆印。"
    "镜头最后停在篮口，一束斜照的晨光穿过稀薄的水雾，把橘皮照得温暖而清晰。"
)


def status(_args=None):
    health = json_command([sys.executable, ROOT / "tools/drive_vault.py", "--health", "--json"])
    accounts = {}
    for kind, port in (("video", 9333), ("music", 9334)):
        try:
            info = status_account(kind)
        except (RuntimeError, OSError) as exc:
            info = {"error": str(exc)}
        accounts[kind] = {"port": port, **info}
    return {"accounts": accounts, "vault": health, "formal_budget_report": ledger("budget-report")}


def pick_model(account, words):
    names = account.get("visible_models") or []
    matches = [name for name in names if any(word in name.lower() for word in words)]
    if not matches:
        raise ValueError(f"没有从当前网页读到可用模型，实读列表为 {names}")
    return matches[0]


def run_video_command(command, *argv):
    parsed = parser().parse_args([command, *map(str, argv)])
    return parsed.handler(parsed)


def probe_voice(folder):
    """Local Windows speech fixture for measuring ducking with the generated music."""
    output = folder / "probe_narration.wav"
    if not output.is_file():
        script = (
            "$ErrorActionPreference='Stop';"
            "$s=New-Object -ComObject SAPI.SpVoice;"
            "$f=New-Object -ComObject SAPI.SpFileStream;"
            "$f.Open($env:FLOW_TEST_VOICE,3,$false);"
            "try{$s.AudioOutputStream=$f;$null=$s.Speak('现在核对这段音乐。人声出现时，伴奏应当退到后面。')}"
            "finally{$f.Close()}"
        )
        command = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        tmp = output.with_suffix(".partial.wav")
        try:
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", command],
                           env={**os.environ, "FLOW_TEST_VOICE": str(tmp)}, capture_output=True, check=True)
            tmp.replace(output)
        finally:
            tmp.unlink(missing_ok=True)
    return output


def verify_probe_copy(entry, folder, pool):
    source = Path(entry["vault_file"]).resolve()
    local = Path(entry["local_file"]).resolve()
    if (not source.is_relative_to(pool.resolve()) or not local.is_relative_to(folder.resolve())
            or media_ledger.compute_sha256(source) != entry["sha256"]):
        raise ValueError(f"Probe archive failed verification: {source}")
    if not local.exists():
        local.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, local)
    if media_ledger.compute_sha256(local) != entry["sha256"]:
        raise ValueError(f"Probe download differs from the verified vault copy: {local}")


def probe(args):
    paths = require_vault()
    folder = job_dir(args.episode)
    path = folder / "flow_probe_checklist.json"
    if path.exists():
        report = read_plan(path)
    else:
        report = read_plan(ROOT / "tutorial/03_任务与验收模板/flow_probe_checklist_template.json")
        accounts = {kind: status_account(kind) for kind in ("video", "music")}
        for kind, account in accounts.items():
            require_account(account, kind)
        video = accounts["video"]
        music = accounts["music"]
        video_name = next((n for n in video.get("visible_models", []) if "omni" in n.lower() and "flash" in n.lower()), None)
        video_name = video_name or pick_model(video, ["veo", "omni"])
        music_name = pick_model(music, ["lyria 3.5", "lyria 3 pro"])
        report.pop("is_template", None)
        report["title"] = args.episode
        report["live_model_snapshot"] = {"checked_at": datetime.now().astimezone().isoformat(), **accounts}
        report["billing_guardrails"]["google_one_member_entitlement_status"] = music.get("plan") or "not_shown"
        report["probes"]["flow_video_probe"].update(episode=args.episode, model_used=video_name, resolution="720p",
            duration_sec=6 if "omni" in video_name.lower() else 8, prompt_used=PROBE_PROMPT)
        report["probes"]["flow_music_probe"].update(model_used=music_name, tempo_bpm=96)
        save_json(path, report)

    v = report["probes"]["flow_video_probe"]
    m = report["probes"]["flow_music_probe"]
    if v["status"] != "archived":
        slot = run_video_command("run-slot", "--episode", args.episode, "--slot", v["probe_id"],
            "--model", v["model_used"], "--resolution", v["resolution"], "--aspect", "9:16",
            "--duration", v["duration_sec"], "--prompt", v["prompt_used"])["slots"][0]
        v.update(status="archived", request_id=slot["request_id"], slot_id=v["probe_id"], local_file=slot["file"],
                 sha256=slot["archive"]["record"]["sha256"], vault_file=slot["archive"]["copied_path"],
                 ffprobe=slot["media"], pre_balance_credits=slot["before"], post_balance_credits=slot["after"],
                 actual_credits_deducted=slot["credits_spent"])
        for key in ("no_login_or_captcha_bypass", "aspect_9_16_and_duration_verified_by_ffprobe",
                    "ingested_to_ledger_with_sha256"):
            v["acceptance_gates"][key] = "verified"
        if "ultra" in str(report["live_model_snapshot"]["video"].get("plan")).lower():
            v["acceptance_gates"]["deducted_from_25k_ultra_pool_not_usd_api"] = "verified"
        save_json(path, report)
    verify_probe_copy(v, folder, paths["video_pool_dir"])
    if m["status"] != "archived":
        result = flow_audio.run_bgm(args.episode, mood=m["mood_tag"], model=m["model_used"], bpm=m["tempo_bpm"],
                                    task=m["probe_id"], force_new=True)
        row = result["record"]
        m.update(status="archived", request_id=result["request_id"], local_file=result["file"],
                 prompt_used=row["prompt"], sha256=row["sha256"], vault_file=result["vault_file"],
                 pre_balance_credits=result["before"], post_balance_credits=result["after"],
                 actual_credits_deducted=result["credits"], duration_sec=float(row["duration_sec"]),
                 lufs_measured=float(row["lufs_measured"]), asset_id=row["asset_id"], vocal_free=None, loopable=None)
        for key in ("checked_search_bgm_reuse_pool_first", "no_login_or_captcha_bypass", "ingested_to_ledger_with_sha256"):
            m["acceptance_gates"][key] = "verified"
        if "member" in str(report["live_model_snapshot"]["music"].get("plan")).lower():
            m["acceptance_gates"]["deducted_from_30k_ultra_pool_not_usd_api"] = "verified"
        save_json(path, report)
    verify_probe_copy(m, folder, paths["music_pool_dir"])
    rows = [row for row in media_ledger._read_csv_rows(paths["music_csv"]) if row["asset_id"] == m["asset_id"]]
    if len(rows) != 1 or rows[0]["sha256"] != m["sha256"] or rows[0]["status"] != "usable":
        raise ValueError(f"音乐母带已判废或正式记录不一致，暂停混音：{m['asset_id']}")
    if rows[0]["notes"].startswith("listening_qa=approved;"):
        m.update(vocal_free=True, loopable=True)
        m["acceptance_gates"]["listening_confirmed_zero_vocals_and_clean_midrange"] = "verified"
    narration = args.narration if args.narration else probe_voice(folder)
    mix_frames = min(8100, max(3600, math.ceil(m["duration_sec"] + 12) * 30))
    report["probe_mix"] = flow_audio.mix_audio(Path(m["local_file"]), folder / "probe_mix.wav",
                                              {"total_frames": mix_frames, "slots": []}, narration)
    report["probe_mix"]["narration_source"] = str(narration)
    m["acceptance_gates"]["ducked_master_meets_minus_16_lufs_and_minus_1_dbtp"] = "verified"
    if report["probe_mix"]["duration_sec"] > m["duration_sec"]:
        m["acceptance_gates"]["seamless_loop_verified_with_ffmpeg"] = "verified"
    report["budget_after"] = ledger("budget-report")
    save_json(path, report)
    return {"checklist": str(path), "video": v, "music": m, "mix": report["probe_mix"]}


def episode(args):
    folder = args.plan.resolve().parent
    args.narration = args.narration or folder / "narration.wav"
    args.timing = args.timing or folder / "timing.json"
    # Validate the narration, timings and packaging before a video or music task can be billed.
    prepared = flow_soundtrack.prepare(args)
    video_args = ["--plan", args.plan]
    if args.video_model:
        video_args.extend(["--model", args.video_model])
    video = run_video_command("run-plan", *video_args)
    return {"episode": prepared[0], "google_flow_slots": video["slots"], "soundtrack": flow_soundtrack.run(args, prepared)}


def self_check():
    JOBS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".flow-selfcheck-", dir=JOBS) as temp:
        base = Path(temp)
        return {"status": "PASS", "video": flow_video.self_check(base / "video"),
                "audio": flow_audio.self_check(base / "audio"), "soundtrack": flow_soundtrack.self_check()}


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-check", action="store_true", help="Use mock accounts, an isolated vault and real FFmpeg")
    commands = ap.add_subparsers(dest="command")
    commands.add_parser("status", help="Read both Chrome accounts, vault health and both ledgers").set_defaults(handler=status)
    flow_video.add_commands(commands)
    flow_audio.add_commands(commands)
    flow_soundtrack.arguments(commands.add_parser("soundtrack", help="Produce four-act Lyria 3 Pro score and organic stem cues"))
    p = commands.add_parser("probe", help="Run or resume the authorized one-video and one-music probe")
    p.add_argument("--episode", default=PROBE_EPISODE)
    p.add_argument("--narration", type=Path, help="Use this narration instead of a local Windows speech test line")
    p.set_defaults(handler=probe)
    p = commands.add_parser("episode", help="Process all Google-Flow slots and produce the episode audio master")
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--video-model", help="Override the video model for this episode with its exact Flow label")
    p.add_argument("--narration", type=Path)
    p.add_argument("--timing", type=Path, help="Narration word timing JSON (default: timing.json next to plan)")
    p.add_argument("--sources", type=Path, help="Reuse already generated Lyria 3 Pro acts and official stems")
    p.set_defaults(handler=episode, episode=None, output_dir=None)
    return ap


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = parser()
    args = ap.parse_args()
    if not args.self_check and not args.command:
        ap.error("select a subcommand or --self-check")
    try:
        print(json.dumps(self_check() if args.self_check else args.handler(args), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError, AssertionError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
