"""Mux an approved 30 fps picture and its R6.4 AAC master, and verify the result."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

from flow_runtime import read_plan


def inspect(path, stream):
    args = ["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
            "stream=codec_name,time_base,start_pts,duration_ts,sample_rate,channels:packet=pts,dts,duration,flags,data_hash",
            "-show_data_hash", "sha256", "-of", "json", str(path)]
    data = json.loads(subprocess.check_output(args))
    return data["streams"][0], data["packets"]


def finish(picture, soundtrack, output, *, plan=None, timeline=None, sync_config=None, sync_report=None):
    picture = picture.resolve(strict=True)
    soundtrack = soundtrack.resolve(strict=True)
    audit = read_plan(soundtrack / "mix_audit.json")
    aac = soundtrack / "master_audio.m4a"
    with aac.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != audit["outputs"][aac.name]["sha256"]:
            raise ValueError("AAC file differs from the signed-off mix audit")
    if output.suffix.lower() != ".mp4" or output.exists():
        raise ValueError(f"Choose a new .mp4 filename: {output}")
    plan = (plan or picture.parent / 'plan.json').resolve(strict=True)
    layout = read_plan(plan)
    if not layout.get('slots'):
        raise ValueError('Empty or missing approved plan slots')
    host = layout.get('track') != 'mastermind_desk' or any(
        s['mode'] == 'P' or s.get('pip_window') is not None for s in layout['slots'])
    if host:
        timeline = (timeline or plan.parent / 'timeline.json').resolve(strict=True)
        report = sync_report or plan.parent / 'host-sync-final.json'
    video, vp = inspect(picture, "v:0")
    audio, ap = inspect(aac, "a:0")
    clock = Fraction(video["time_base"])
    frames = audit["total_frames"]
    if (video["codec_name"] != "h264" or clock.numerator != 1 or video["start_pts"] != 0 or len(vp) != frames
            or any(int(p["pts"]) * clock != Fraction(i, 30) for i, p in enumerate(sorted(vp,key=lambda p:int(p["pts"]))))):
        raise ValueError("The approved picture must have a continuous 30 fps H.264 timeline matching the score")
    if (audio["codec_name"] != "aac" or audio["start_pts"] != 0 or audio["channels"] != 2
            or int(audio["sample_rate"]) != 48000 or Fraction(audio["time_base"]) * audio["duration_ts"] * 48000 != frames * 1600):
        raise ValueError("The AAC master must cover the same timeline at 48 kHz stereo")
    output.parent.mkdir(parents=True, exist_ok=True)
    serial = uuid.uuid4().hex
    temp = output.parent / f'.release-{serial}.mp4'
    receipt = None
    try:
        subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(picture),"-i",str(aac),
                        "-map","0:v:0","-map","1:a:0","-c","copy","-video_track_timescale",str(clock.denominator),
                        "-movie_timescale","48000","-movflags","+faststart",str(temp)], check=True)
        if inspect(temp,"v:0") != (video, vp) or inspect(temp,"a:0") != (audio, ap):
            raise ValueError("Picture or audio packets, timestamps or stream duration changed during mux")
        subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(temp),"-map","0:v:0","-map","0:a:0","-f","null","-"],check=True)
        if host:
            report.parent.mkdir(parents=True, exist_ok=True)
            receipt = report.with_name(f'.{report.name}.{serial}.tmp')
            gate = [sys.executable, Path(__file__).with_name('verify_host_sync.py'), '--video', temp,
                    '--plan', plan, '--timeline', timeline, '--report', receipt]
            if sync_config:
                gate.extend(['--config', sync_config])
            try:
                subprocess.run(gate, check=True)
            except subprocess.CalledProcessError:
                if receipt.is_file():
                    receipt.replace(report)
                raise
            proof = read_plan(receipt)
            if proof['status'] != 'PASS':
                raise ValueError('Final host evidence did not pass')
            proof['video'] = str(output.resolve())
            for row in proof['audio_zero_checks']:
                if Path(row['path']).resolve() == temp.resolve():
                    row['path'] = proof['video']
            receipt.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        if os.name == "nt":
            temp.rename(output)
        else:
            os.link(temp,output)
        if receipt:
            receipt.replace(report)
    finally:
        temp.unlink(missing_ok=True)
        if receipt:
            receipt.unlink(missing_ok=True)
    return {"host_sync_report": str(report.resolve()) if host else None, "movie":str(output.resolve()),"identical_video_packets":frames,"audio_samples":frames*1600,"decode":"passed"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--picture",type=Path,required=True,help="Locked picture including all shots, subtitles and PIP")
    cli.add_argument("--soundtrack",type=Path,required=True,help="Folder with mix_audit.json and master_audio.m4a")
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument('--plan', type=Path, help='Approved plan (default plan.json beside picture)')
    cli.add_argument('--timeline', type=Path, help='Presenter time map (default timeline.json beside plan)')
    cli.add_argument('--sync-config', type=Path, help='Optional source/slot-specific face ROI calibration')
    cli.add_argument('--sync-report', type=Path, help='Default host-sync-final.json beside plan')
    args = cli.parse_args()
    print(json.dumps(finish(args.picture,args.soundtrack,args.out,plan=args.plan,timeline=args.timeline,
                            sync_config=args.sync_config,sync_report=args.sync_report),ensure_ascii=False))
