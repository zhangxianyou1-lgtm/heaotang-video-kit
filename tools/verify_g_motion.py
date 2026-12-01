"""Verify motion continuity of G-slot surreal spectacle videos and reject frozen/U-turn clips.

Decodes frames at 10 fps (180x320 luma), checks:
1. Per-second mean frame-to-frame motion (prevents 3-4s wax-statue tail freezes like old EP02/EP13).
2. Maximum contiguous near-frozen span (< 1.5s at diff < 0.55 luma units).
3. End-vs-start irreversible visual delta (prevents U-shaped return-to-origin traps like old EP13).
4. Optional `--best-window 6.0` finder to locate the highest-continuity active 6.000s window inside an 8.0s Veo 3.1 clip.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

W, H, FPS = 180, 320, 10
FRAME_BYTES = W * H


def decode_luma_frames(video_path: Path) -> list[bytes]:
    cmd = [
        'ffmpeg', '-v', 'error', '-i', str(video_path),
        '-vf', f'fps={FPS},scale={W}:{H}:flags=area,format=gray',
        '-f', 'rawvideo', '-pix_fmt', 'gray', '-',
    ]
    raw = subprocess.check_output(cmd)
    n = len(raw) // FRAME_BYTES
    if n < 20:
        raise ValueError(f'{video_path}: decoded too few frames ({n} @ {FPS}fps)')
    return [raw[i * FRAME_BYTES:(i + 1) * FRAME_BYTES] for i in range(n)]


def frame_diff(a: bytes, b: bytes) -> tuple[float, float]:
    diffs = [abs(x - y) for x, y in zip(a, b)]
    mean_d = sum(diffs) / len(diffs)
    diffs.sort()
    p95_d = float(diffs[int(len(diffs) * 0.95)])
    return round(mean_d, 3), round(p95_d, 3)


def analyze_window(frames: list[bytes], start_idx: int = 0, count: int | None = None,
                   freeze_thresh: float = 1.0, max_freeze_sec: float = 1.2,
                   min_active_sec_ratio: float = 0.80, min_end_p95: float = 20.0) -> dict:
    sub = frames[start_idx:] if count is None else frames[start_idx:start_idx + count]
    step_diffs = [frame_diff(sub[i], sub[i + 1])[0] for i in range(len(sub) - 1)]
    secs = max(1, (len(step_diffs) + FPS - 1) // FPS)
    per_sec = []
    for s in range(secs):
        chunk = step_diffs[s * FPS:(s + 1) * FPS]
        per_sec.append(round(sum(chunk) / len(chunk), 3) if chunk else 0.0)

    longest_freeze = cur_freeze = 0
    for d in step_diffs:
        if d < freeze_thresh:
            cur_freeze += 1
            longest_freeze = max(longest_freeze, cur_freeze)
        else:
            cur_freeze = 0
    longest_freeze_sec = round(longest_freeze / FPS, 2)
    active_secs = sum(1 for m in per_sec if m >= freeze_thresh)
    active_ratio = round(active_secs / len(per_sec), 3)
    end_mean, end_p95 = frame_diff(sub[0], sub[-1])

    issues = []
    if longest_freeze_sec > max_freeze_sec:
        issues.append(f'longest_freeze_sec={longest_freeze_sec}s > {max_freeze_sec}s (wax-statue freeze)')
    if active_ratio < min_active_sec_ratio:
        issues.append(f'active_sec_ratio={active_ratio} < {min_active_sec_ratio} (per_sec={per_sec})')
    if end_p95 < min_end_p95:
        issues.append(f'end_vs_start_p95={end_p95} < {min_end_p95} (U-turn or micro-motion trap)')

    return {
        'status': 'PASS' if not issues else 'FAIL',
        'start_sec': round(start_idx / FPS, 2),
        'duration_sec': round(len(sub) / FPS, 2),
        'mean_step_diff': round(sum(step_diffs) / len(step_diffs), 3),
        'per_sec_motion': per_sec,
        'longest_freeze_sec': longest_freeze_sec,
        'active_sec_ratio': active_ratio,
        'end_vs_start_mean': end_mean,
        'end_vs_start_p95': end_p95,
        'issues': issues,
    }


def find_best_window(frames: list[bytes], target_sec: float = 6.0) -> dict:
    need = int(round(target_sec * FPS))
    if len(frames) <= need:
        return analyze_window(frames, 0, len(frames))
    best = None
    for st in range(0, len(frames) - need + 1):
        res = analyze_window(frames, st, need)
        score = (
            (1000.0 if res['status'] == 'PASS' else 0.0)
            + res['active_sec_ratio'] * 100.0
            - res['longest_freeze_sec'] * 30.0
            + min(res['end_vs_start_p95'], 60.0) * 0.5
            + min(res['mean_step_diff'], 8.0) * 5.0
        )
        res['score'] = round(score, 2)
        if best is None or res['score'] > best['score']:
            best = res
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('videos', nargs='+', type=Path)
    parser.add_argument('--best-window', type=float, help='Find optimal N-second active sub-window (e.g. 6.0).')
    args = parser.parse_args()

    results = []
    failed = False
    for vp in args.videos:
        frames = decode_luma_frames(vp)
        res = find_best_window(frames, args.best_window) if args.best_window else analyze_window(frames)
        res['video'] = str(vp)
        results.append(res)
        if res['status'] != 'PASS':
            failed = True
    print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=2))
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
