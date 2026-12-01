"""Check the delivered movie against the camera PTS and audio, for every P and PIP.

All image coordinates in calibration JSON are [x,y,width,height] in a 240x426 
portrait reference plane. For another composition, set 'reference_size',
'mouth_roi' and 'head_roi'; 'pip_vertical_anchor' defaults to R6.4's 0.31.
A slot can override these fields via config.slots[task_id]. Multiple camera takes
in one slot must use the same composition or use config.sources[filename] to
override its reference-plane ROIs. Stills, insufficient evidence, or a wrong
placement must be investigated rather than silently dropping a PIP.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from fractions import Fraction

import numpy as np

FPS = 30
SR = 12000
RADIUS = .5
DEFAULT = {"reference_size":[240,426], "mouth_roi":[82,192,84,66],
           "head_roi":[54,104,136,222], "pip_vertical_anchor":.31}

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def run(args):
    return subprocess.check_output([str(i) for i in args])

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def require(ok,message):
    if not ok:
        raise ValueError(message)

def probe(path):
    return json.loads(run(["ffprobe","-v","error","-show_streams","-of","json",path]))["streams"]

def pts(path):
    frames=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-threads","2",
            "-show_frames","-show_entries","frame=best_effort_timestamp_time","-of","json",path]))
    t=np.array([float(f["best_effort_timestamp_time"]) for f in frames["frames"]])
    require(len(t)>0 and np.all(np.diff(t)>0),f"Invalid presentation timestamps: {path}")
    return t

def audio(path,bandpass=True):
    filters="aresample=48000:async=1:first_pts=0"
    if bandpass:filters+=",highpass=f=220,lowpass=f=4000"
    samples=run(["ffmpeg","-nostdin","-v","error","-copyts","-i",path,"-map","0:a:0",
        "-af",filters,"-ac",1 if bandpass else 2,"-ar",SR if bandpass else 48000,
        "-f","f32le","-"])
    x=np.frombuffer(samples,"<f4")
    return x if bandpass else x.reshape(-1,2)

def image_grid(path,cfg,kind,slot=None,channel="P",host_geometry=None):
    rw,rh=map(int,cfg["reference_size"]); x,y,w,h=map(int,cfg[kind])
    require(rw>0 and rh>0 and w>=8 and h>=8 and 0<=x<=rw-w and 0<=y<=rh-h,
            f"ROI {kind} lies outside the calibration plane")
    filters=[]
    if host_geometry is not None:
        width, height = host_geometry["width"], host_geometry["height"]
        require(host_geometry["layout"] == "fit_center" and
                all(type(v) is int and v > 0 and v % 2 == 0 for v in (width, height)),
                "Unsupported camera-to-host projection in timeline")
        # The universal cutter letterboxes each camera into the master first.
        filters.extend([f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2",
                        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2", "setsar=1"])
    args=["ffmpeg","-nostdin","-v","error","-threads",2]
    if slot is not None:args+=["-ss",f"{slot['start_frame']/FPS:.9f}"]
    args+=["-i",path,"-an","-filter_threads",1]
    if channel=="PIP":
        box=slot["pip_window"];width,height=int(box["w"]),int(box["h"])
        scale=width/rw
        top=round((rh*scale-height)*cfg['pip_vertical_anchor'])
        rx,ry=round(x*scale),round(y*scale)-top
        cw,ch=round(w*scale),round(h*scale)
        require(0<=rx<=width-cw and 0<=ry<=height-ch and min(cw,ch)>=4,
                f"{slot['task_id']}: {kind} not entirely inside PIP; calibrate --config")
        filters.append(f"crop={cw}:{ch}:{box['x']+rx}:{box['y']+ry}")
    else:
        filters.extend([f"scale={rw}:{rh}:flags=area",f"crop={w}:{h}:{x}:{y}"])
    gw,gh=(42,33) if kind=="mouth_roi" else (68,111)
    filters += [f"scale={gw}:{gh}:flags=area","format=gray","settb=1/30","setpts=N"]
    if slot is not None:args+=["-frames:v",slot["end_frame"]-slot["start_frame"]]
    raw=run(args+["-vf",",".join(filters),"-threads",1,"-fps_mode","passthrough","-pix_fmt","gray","-f","rawvideo","-"])
    return np.frombuffer(raw,np.uint8).reshape(-1,gw*gh)


def normalized(pix):
    x = pix.astype(np.float32)
    x -= x.mean(axis=1, keepdims=True)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)


def sound_match(src, mix, f, expected):
    # Preserve pitch across a short WSOLA grain. Reject periodic or inaudible grains.
    half = round(.022*SR)
    center = round(f*SR/30)
    q = mix[center-half:center+half]
    left = max(0, round((expected-RADIUS)*SR)-half)
    right = min(len(src), round((expected+RADIUS)*SR)+half)
    s = src[left:right]
    if len(q) != 2*half or len(s) < len(q):
        return None
    q = q-q.mean()
    power = np.cumsum(np.r_[0., s.astype(np.float64)**2])
    total = np.cumsum(np.r_[0., s.astype(np.float64)])
    n = len(q)
    energy = power[n:]-power[:-n]-(total[n:]-total[:-n])**2/n
    score = waveform_ncc(s, q, energy)
    i = int(np.argmax(score))
    best = float(score[i])
    # The strongest other peak at least 8 ms away tests pitch-period ambiguity.
    score[max(0,i-96):i+97] = -1
    gap = best - float(score.max())
    rms = np.sqrt(max(0,energy[i])/n)
    return (left+i+half)/SR, best, gap, rms


def waveform_ncc(region, query, energy):
    # Muted camera audio has nearly zero variance. Cumulative-energy cancellation
    # there must not turn a numerical residue into a high-confidence speech match.
    usable = energy >= len(query) * 1.e-8
    result = np.full(len(energy), -1., dtype=np.float64)
    divisor = np.sqrt(np.maximum(energy, 0.)) * np.linalg.norm(query)
    np.divide(np.correlate(region, query, 'valid'), divisor, out=result,
              where=usable & (divisor > 0.))
    return np.clip(result, -1., 1.)


def dry_clock_check(dry, mix, frame):
    """Independently test a grain inside a single frame against the edited voice.

    Mastering may add music and change gain. Detect a stronger out-of-window
    waveform, even when that displacement lasts too briefly for neighbouring
    camera/WSOLA grains to corroborate it.
    """
    step = SR // FPS
    center = frame * step + step // 2
    half = round(.014 * SR)
    start, stop = center-half, center+half
    reference = dry[start:stop]
    query = mix[start:stop]
    query = query-query.mean()
    source_rms = float(np.std(reference))
    delivered_rms = float(np.sqrt(np.mean(query*query)))
    if source_rms > .002 and delivered_rms < source_rms * .005:
        return {"frame": frame, "reason": "voiced dry grain missing from final audio",
                "dry_rms": source_rms, "delivered_rms": delivered_rms}
    if delivered_rms < .001:
        return None
    left = max(0, start-round(RADIUS*SR))
    right = min(len(dry), stop+round(RADIUS*SR))
    region = dry[left:right]
    width = len(query)
    sums = np.cumsum(np.r_[0., region.astype(np.float64)])
    powers = np.cumsum(np.r_[0., region.astype(np.float64)**2])
    local_energy = powers[width:] - powers[:-width] - (sums[width:]-sums[:-width])**2 / width
    scores = waveform_ncc(region, query, local_energy)
    best = int(np.argmax(scores))
    nominal = start-left
    legal = scores[max(0,nominal-step):nominal+step+1]
    best_ncc = float(scores[best])
    legal_ncc = float(legal.max())
    if abs(best-nominal) > step and best_ncc >= .82 and best_ncc-legal_ncc >= .14:
        return {"frame": frame, "reason": "final audio matches another dry frame",
                "offset_frames": (best-nominal)/step, "best_ncc": best_ncc,
                "best_ncc_within_one_frame": legal_ncc}
    if source_rms >= .01 and legal_ncc < .30:
        return {"frame": frame, "reason": "strong dry speech is not observable within one output frame",
                "best_ncc_within_one_frame": legal_ncc, "dry_rms": source_rms}
    return None


def vision_scores(q,z,stamp,times):
    lo,hi=stamp.searchsorted([times[0]-RADIUS,times[-1]+RADIUS]); z=z[lo:hi]; stamp=stamp[lo:hi]
    allowed=abs(times[:,None]-stamp[None,:])<RADIUS
    def lookup(images):
        corr=images@z.T
        corr[~allowed]=-1
        ids=corr.argmax(axis=1)
        peaks=corr[np.arange(len(ids)),ids].copy()
        corr[np.arange(len(ids)),ids]=-1
        return ids+lo,peaks,peaks-corr.max(axis=1)
    raw,raw_ncc,raw_gap=lookup(q)
    local=np.arange(len(q))
    def calibrated(span):
        adjusted=q.copy()
        for i in local:
            # Alternate frames are held out. No edit indices enter the colour estimate.
            anchors=(local%2!=i%2)&(raw_gap>.001)
            near=np.flatnonzero(anchors & (abs(local-i)<=span))
            if len(near)<3: near=np.flatnonzero(anchors)
            if len(near)<3: continue
            adjusted[i]-=np.median(q[near]-z[raw[near]-lo],axis=0)
        adjusted/=np.maximum(1e-9,np.linalg.norm(adjusted,axis=1,keepdims=True))
        return lookup(adjusted)
    idx,ncc,gap=calibrated(16)
    second,_,_=calibrated(48)
    return raw,raw_ncc,raw_gap,idx,ncc,gap,second


def record(seg, slot, final_pixels, mix, b, a, stamp, z, sound):
    rows=[]
    source=Path(seg["source"])
    slope=(seg["source_end"]-seg["source_start"])/(seg["end_frame"]-seg["start_frame"])
    q = normalized(final_pixels[a-slot["start_frame"]:b-slot["start_frame"]])
    e=seg["source_start"]+(np.arange(a,b)-seg["start_frame"])*slope
    raw,uncal_ncc,uncal_gap,idxs,scores,margins,independent=vision_scores(q,z,stamp,e)
    for f in range(a,b):
        expected = seg["source_start"] + (f-seg["start_frame"])*slope
        i=f-a
        idx=int(idxs[i])
        v,margin=float(scores[i]),float(margins[i])
        orig_t = float(stamp[idx])
        row = dict(slot=slot["task_id"],frame=f,source=source.name,orig_frame=idx,orig_pts=round(orig_t,6),
                   expected_pts=round(expected,6),vision_ncc=round(v,6),vision_gap=round(margin,6),
                   uncal_frame=int(raw[i]),uncal_pts=round(float(stamp[raw[i]]),6),
                   uncal_ncc=round(float(uncal_ncc[i]),6),uncal_gap=round(float(uncal_gap[i]),6),
                   vision_second_frame=int(independent[i]),
                   source_seconds_per_frame=slope, expected_image_ncc=round(float(z[np.argmin(abs(stamp-expected))]@q[i]),6),
                   nearest_pts_frame=int(np.argmin(abs(stamp-expected))),
                   eligible=a <= f < b and (f-seg["start_frame"])*slope >= .024 and (seg["end_frame"]-f)*slope >= .024)
        am = sound_match(sound,mix,f,expected)
        if am:
            t, conf, gap, rms = am
            offset = (t-orig_t)/slope
            row.update(audio_pts=round(t,6),audio_ncc=round(conf,5),audio_gap=round(gap,5),
                       src_rms=round(float(rms),6),offset_output_frames=offset)
        row["visual_ok"] = v > .94 and margin > .00018 and idx==int(independent[i])
        row["audio_ok"] = bool(am and conf >= .65 and gap >= .055 and rms > .0012)
        rows.append(row)
    # Confirm that two other independently matched grains in +/- 8 frames follow
    # the same audio clock. This rejects periodic/SFX correlations in speech gaps.
    for j,row in enumerate(rows):
        lag = row.get("audio_pts",0)-row["expected_pts"]
        adjacent = [r for r in rows[max(0,j-8):j+9] if r["frame"]!=row["frame"] and r["audio_ok"]]
        row["supporting_grains"]=sum(abs((r["audio_pts"]-r["expected_pts"])-lag)<.015 for r in adjacent)
        row["trusted"] = row["eligible"] and row["visual_ok"] and row["audio_ok"] and row["supporting_grains"]>=2
    return rows


def span_runs(mask):
    bounds=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return [(int(a),int(b)) for a,b in bounds]

def camera(path,cfg,cache):
    key=(path,tuple(cfg["reference_size"]),tuple(cfg["mouth_roi"]))
    if key not in cache["images"]:
        image=image_grid(path,cfg,"mouth_roi",host_geometry=cache["host_geometry"])
        if path not in cache["tracks"]:
            cache["tracks"][path]=(pts(path),audio(path))
        stamp,sound=cache["tracks"][path]
        require(len(image)==len(stamp),f"{path}: frame count differs from PTS")
        cache["images"][key]=stamp,normalized(image),sound
    return cache["images"][key]

def pauses(timeline):
    windows=timeline.get("sentence_windows")
    if windows:
        pairs=[(a.get("measured_end_sec",a["end_sec"]), b.get("measured_start_sec",b["start_sec"])) for a,b in zip(windows,windows[1:])]
    else:
        pairs=[(s["start_frame"]/FPS,s["end_frame"]/FPS) for s in timeline["segments"] if s["kind"]=="gap"]
    return pairs

def silence_checks(path,intervals,frames,dry):
    stream=next(s for s in probe(path) if s["codec_type"]=="audio")
    require(int(stream["sample_rate"])==48000 and stream["channels"]==2,f"{path}: expected 48 kHz stereo")
    if dry:require(stream["codec_name"].startswith("pcm_"),"Dry narration must be PCM")
    sound=audio(path,False);expected=frames*1600
    require(len(sound)>=expected and len(sound)<expected+1024,f"{path}: decoded audio length differs from timeline")
    rows=[]
    for a,b in intervals:
        require(0<=a<b<=frames/FPS+1e-6,"Invalid pause measurement boundaries")
        clipped=sound[round(a*48000):round(b*48000)]
        zeros=span_runs(np.all(clipped==0,axis=1))
        rows.append(dict(start_sec=a,end_sec=b,max_zero_samples=max((z-y for y,z in zeros),default=0)))
    worst=max((r['max_zero_samples'] for r in rows),default=0)
    return dict(path=str(path),sha256=sha(path),decoded_samples=len(sound),pauses_checked=len(rows),pauses=rows,
                max_zero_samples=worst,max_zero_ms=worst/48,passed=worst<240)

def validate_layout(plan,timeline,video):
    count=timeline["total_frames"]
    require(isinstance(count,int) and count>0 and plan["total_frames"]==count,"Plan and presenter timelines have different lengths")
    streams=probe(video);vs,=[s for s in streams if s["codec_type"]=="video" and not s.get('disposition',{}).get('attached_pic')]
    require(Fraction(vs["avg_frame_rate"])==FPS,"Expected 30 fps")
    positions=pts(video)
    require(len(positions)==count and np.allclose(positions,np.arange(count)/FPS,rtol=0,atol=.000011),
            "Final movie is not a continuous 30 fps presentation timeline")
    for label,spans in [('plan',plan['slots']),('timeline',timeline['segments'])]:
        cursor=0
        for s in spans:
            a,b=s["start_frame"],s["end_frame"]
            require(isinstance(a,int) and isinstance(b,int) and a==cursor and b>a,f"{label}: invalid frame range at {cursor}")
            cursor=b
        require(cursor==count,f"{label}: incomplete coverage")
    ids=[s['task_id'] for s in plan['slots']]
    require(len(set(ids))==len(ids),"Duplicate slot identifier")
    for slot in plan['slots']:
        if slot.get('pip_window') is not None:
            box=slot['pip_window']
            require(all(isinstance(box[k],int) for k in ('x','y','w','h')) and min(box['w'],box['h'])>0
                    and 0<=box['x']<=vs['width']-box['w'] and 0<=box['y']<=vs['height']-box['h'],
                    f"{slot['task_id']}: invalid PIP rectangle")
    for s in timeline['segments']:
        require(s["kind"] in ("speech","gap") and 0<=s["source_start"]<s["source_end"],"Invalid source timeline segment")

def resolve_source(name,base,source_root):
    p=Path(name)
    if source_root:
        p=source_root/(p.name if p.is_absolute() else p)
    elif not p.is_absolute():
        p=base/p
    return p.resolve(strict=True)

def inspect_slot(movie,slot,channel,timeline,settings,mix,cache):
    a,b=slot["start_frame"],slot["end_frame"]
    rows = []
    held = []
    last_wide = equal_start = None
    slotcfg=settings.get("slots",{}).get(slot["task_id"],{})
    images={}
    for seg in timeline["segments"]:
        lo=max(a,seg["start_frame"]);hi=min(b,seg["end_frame"])
        if lo>=hi:continue
        path=Path(seg["source"])
        cfg={**DEFAULT,**settings,**settings.get('sources',{}).get(path.name,{}),**slotcfg}
        key=tuple(tuple(cfg[k]) for k in ('reference_size','mouth_roi','head_roi'))+(cfg['pip_vertical_anchor'],)
        if key not in images:
            mouth=image_grid(movie,cfg,"mouth_roi",slot,channel)
            head=image_grid(movie,cfg,"head_roi",slot,channel)
            require(len(head)==len(mouth)==b-a,f"{slot['task_id']}: missing output frames")
            images[key]=(mouth,head)
        mouth,head=images[key]
        # Include cuts between edit segments: the displayed head must keep moving.
        for f in range(lo,hi):
            curr=head[f-a]
            if last_wide is not None and np.array_equal(last_wide,curr):
                if equal_start is None:equal_start=f-1
            else:
                if equal_start is not None and f-equal_start>=3:held.append([equal_start,f])
                equal_start=None
            last_wide=curr
        if seg["kind"]=="speech":
            stamp,z,sound=camera(path,cfg,cache)
            require(seg['source_end']<=stamp[-1]+.12,f"{path}: speech exceeds camera PTS")
            for first in range(lo,hi,360):
                group=record(seg,slot,mouth,mix,min(hi,first+360),first,stamp,z,sound)
                rows.extend(group)
    if equal_start is not None and b-equal_start>=3:held.append([equal_start,b])
    trusted=[r for r in rows if r['trusted']]
    optical=[r for r in rows if r['visual_ok']]
    worst=max(trusted,key=lambda r:abs(r['offset_output_frames']),default=None)
    optical_off=[r for r in optical if abs(r['orig_pts']-r['expected_pts'])>r['source_seconds_per_frame']*1.00001]
    mismatched=[r for r in rows if r['expected_image_ncc']<.91]
    dry_issues = []
    for row in rows:
        frame = row['frame']
        if frame not in cache['dry_clock']:
            cache['dry_clock'][frame] = dry_clock_check(cache['dry_audio'], mix, frame)
        if cache['dry_clock'][frame] is not None:
            dry_issues.append(cache['dry_clock'][frame])
    unmatched = np.zeros(b-a, dtype=bool)
    for row in rows:
        unmatched[row["frame"]-a] = not row["trusted"]
    uncovered = max((end-start for start, end in span_runs(unmatched)), default=0)
    need=min(3,len(rows))
    issues=[]
    if held:issues.append("3 or more consecutive identical head/neck ROI frames")
    if rows and len(trusted)<max(need,len(rows)*.10):issues.append("Insufficient independently matched speech frames")
    if uncovered>=30:issues.append("At least one second of continuous speech without corroborated A/V evidence")
    if not rows:issues.append("No speech evidence within the planned presenter slot")
    if optical_off:issues.append("Observed presenter frames diverge from the original speech timeline by more than one frame")
    if mismatched:issues.append("Displayed mouth ROI fails the scheduled source-image coverage check")
    if dry_issues:issues.append("Dry narration and delivered audio disagree in individual speech frames")
    if worst and abs(worst['offset_output_frames'])>1:issues.append("Original camera mouth and delivered voice differ by more than one frame")
    return dict(slot=slot['task_id'],type=channel,start_frame=a,end_frame=b,speech_frames=len(rows),reliable_joint_frames=len(trusted),
                reliable_visual_frames=len(optical),longest_unmatched_speech_run=uncovered,exact_holds_3_plus=held,
                wrong_visual_frame_count=len(optical_off),wrong_visual_examples=optical_off[:3],
                dry_mix_frames_checked=len(rows),dry_mix_conflicts=len(dry_issues),dry_mix_examples=dry_issues[:8],
                max_dry_mix_conflict_frames=max((abs(r['offset_frames']) for r in dry_issues if 'offset_frames' in r),default=None),
                source_appearance_mismatches=len(mismatched),min_expected_image_ncc=min((r['expected_image_ncc'] for r in rows),default=None),
                max_abs_av_error_frames=round(abs(worst['offset_output_frames']),5) if worst else None,worst=worst,issues=issues)

def verify(video,plan_path,timeline_path,dry_audio,source_root=None,config=None):
    plan=read(plan_path);timeline=read(timeline_path)
    validate_layout(plan,timeline,video)
    dry = dry_audio or timeline_path.parent / timeline.get('narration_file', 'narration.wav')
    before = sha(video)
    camera_paths = {seg['source']: resolve_source(seg['source'], timeline_path.parent, source_root)
                    for seg in timeline['segments']}
    require(len(set(camera_paths.values())) == len(camera_paths),
            "Distinct timeline sources resolve to the same camera file")
    hashes = timeline.get('source_sha256')
    if hashes is not None:
        require(set(hashes) == set(camera_paths), "Camera hash receipt is incomplete")
        for name, path in camera_paths.items():
            require(sha(path) == hashes[name], f"Camera SHA-256 mismatch: {path}")
    for seg in timeline['segments']:
        seg['source'] = str(camera_paths[seg['source']])
    intervals=pauses(timeline)
    checks=[silence_checks(dry,intervals,timeline['total_frames'],True),silence_checks(video,intervals,timeline['total_frames'],False)]
    if timeline.get('narration_sha256'):
        require(timeline['narration_sha256']==checks[0]['sha256'],"Dry narration hash differs from the cut receipt")
    cache = {"tracks": {}, "images": {}, "host_geometry": timeline.get("host_geometry"),
             "dry_audio": audio(dry), "dry_clock": {}}
    mix = audio(video)
    results = []
    for slot in plan['slots']:
        channels=[]
        if slot['mode']=='P':channels.append('P')
        if slot.get('pip_window') is not None:channels.append('PIP')
        for ch in channels:
            entry=inspect_slot(video,slot,ch,timeline,config or {},mix,cache)
            results.append(entry)
            print(f"{entry['slot']} {ch}: {entry['reliable_joint_frames']}/{entry['speech_frames']} joint, max={entry['max_abs_av_error_frames']}, {entry['issues']}",file=sys.stderr,flush=True)
    require(results or plan.get('track')=='mastermind_desk',"No P or PIP present in the presenter plan")
    require(sha(video)==before,"Final movie changed while it was under inspection")
    passed=all(not r['issues'] for r in results) and all(s['passed'] for s in checks)
    return dict(status='PASS' if passed else 'FAIL',video=str(video),video_sha256=before,plan_sha256=sha(plan_path),timeline_sha256=sha(timeline_path),
        frames=timeline['total_frames'],speed=timeline.get('speed'),slots=results,gate_applicable=bool(results),
        full_screen_count=sum(r['type']=='P' for r in results),pip_count=sum(r['type']=='PIP' for r in results),
        speech_frames=sum(r['speech_frames'] for r in results),reliable_joint_frames=sum(r['reliable_joint_frames'] for r in results),
        max_abs_av_error_frames=max((r['max_abs_av_error_frames'] for r in results if r['max_abs_av_error_frames'] is not None),default=None),
        dry_mix_frames_checked=len(cache['dry_clock']),
        dry_mix_conflicts=sum(v is not None for v in cache['dry_clock'].values()),
        audio_zero_checks=checks,method="Original presentation timestamps and face ROI matched to the final movie, with independent 44ms normalized waveform matches. All speech frames additionally compared to scheduled source appearance and to the mastered voice using a 28ms edited-narration grain. Ambiguous camera grains are counted separately.")

def main():
    cli=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('--video','--movie',type=Path,required=True)
    cli.add_argument('--plan',type=Path,required=True)
    cli.add_argument('--timeline',type=Path,required=True)
    cli.add_argument('--dry-audio',type=Path)
    cli.add_argument('--source-root',type=Path,help='Optional directory used to relocate original camera files')
    cli.add_argument('--config',type=Path,help='Optional JSON ROI calibration')
    cli.add_argument('--report',type=Path,help='Write evidence and any failure reason as JSON')
    args=cli.parse_args()
    try:
        result=verify(args.video,args.plan,args.timeline,args.dry_audio,args.source_root,read(args.config) if args.config else None)
    except (ValueError,KeyError,TypeError,OSError,StopIteration,IndexError,subprocess.CalledProcessError) as e:
        result={'status':'FAIL','video':str(args.video),'error':str(e)}
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        tmp=args.report.with_name(args.report.name+'.'+uuid.uuid4().hex+'.tmp')
        tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,args.report)
    print(json.dumps({k:v for k,v in result.items() if k not in ('slots','audio_zero_checks')},ensure_ascii=False))
    return int(result['status']!='PASS')

if __name__=='__main__':
    sys.exit(main())
