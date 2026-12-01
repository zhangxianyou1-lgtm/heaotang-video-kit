"""Four-act documentary score and frame-aligned accents cut from official Lyria stems."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import wave
import zipfile

import numpy as np

import flow_audio
from flow_runtime import CONNECTOR, JOBS, job_dir, read_plan, require_vault, save_json
from media_ledger import _ledger_lock, compute_sha256

RATE = 48_000
FRAME = 1_600
MODEL = "Lyria 3 Pro"
BED_RELATIVE_TO_NARRATION_DB = -10.2
HIT_RELATIVE_TO_VOICE_DB = {"click": -12, "low": -8, "swell": -13}


def ff(*args, data=None):
    result = subprocess.run(["ffmpeg","-v","error","-nostdin","-y",*map(str,args)],
                            input=data, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8","replace")[-2500:])
    return result.stdout


def floats(path, *filters):
    options = ["-af", ",".join(filters)] if filters else []
    raw = ff("-i",path,"-map","0:a:0",*options,"-ar",RATE,"-ac","2","-f","f32le","-")
    samples = np.frombuffer(raw, "<f4").reshape(-1,2)
    if not len(samples) or not np.isfinite(samples).all():
        raise ValueError(f"Empty or non-finite audio: {path}")
    return samples


def save_wave(path, samples, codec="pcm_f32le"):
    data = np.ascontiguousarray(samples,dtype="<f4")
    ff("-f","f32le","-ar",RATE,"-ac","2","-i","-","-c:a",codec,path,data=memoryview(data).cast("B"))


def db(value):
    return 10**(value/20)


def peak(samples):
    return max(float(np.max(samples,initial=0)),float(-np.min(samples,initial=0)))


def edges(n):
    return np.linspace(0,1,n,dtype=np.float32)


def mute_windows(audio, windows):
    for start,end in windows:
        audio[start:end]=0


def opening_trim(path):
    """Keep the natural lead-in unless a sustained quiet opening would miss the picture cut."""
    analysis_rate=12000
    hop=240
    raw=ff("-i",path,"-map","0:a:0","-ar",analysis_rate,"-ac",2,"-f","f32le","-")
    signal=np.frombuffer(raw,"<f4").reshape(-1,2)
    blocks=signal[:len(signal)//hop*hop].reshape(-1,hop,2)
    if len(blocks)<5:
        return 0
    level=np.sqrt(np.einsum("ijk,ijk->i",blocks,blocks)/(hop*2))
    audible=level>max(.0004,.07*float(np.quantile(level,.85)))
    starts=np.flatnonzero(audible & (np.convolve(np.r_[audible,[False]*4],np.ones(5),mode="valid")>=3))
    if not len(starts):
        raise ValueError(f"Act master has no sustained musical onset: {path}")
    onset=int(starts[0])*hop*(RATE//analysis_rate)
    return max(0,onset-RATE//100) if onset>RATE*.30 else 0


def verified_sources(plan, sources):
    """Bind a supplied manifest to the locally reconciled provider jobs, formal vault, and ZIP members."""
    takes = sources["tracks"]
    by_id = {row["id"]:row for row in takes}
    if len(takes)!=len(by_id) or not {a["id"] for a in plan["acts"]}.issubset(by_id):
        raise ValueError("Missing or duplicate act masters")
    fields=("composer_evidence","song_id","receipt","request_id","upstream_id","asset_id","vault_file","sha256")
    if not all(row.get("model")==MODEL and all(row.get(k) for k in fields) for row in takes):
        raise ValueError("Missing official Lyria 3 Pro composer evidence and reconciliation receipt")
    fields=("native_member","native_file","native_sha256","file","sha256","archive","archive_sha256",
            "vault_archive","parent_asset_id","track_id","song_id","request_id","role")
    if not sources.get("stems") or not all(all(s.get(k) for k in fields) for s in sources["stems"]):
        raise ValueError("Official Get stems WAVs, original ZIP and export receipt are required")
    vault=require_vault()
    with vault["music_csv"].open(encoding="utf-8-sig",newline="") as stream:
        registered={r["asset_id"]:r for r in csv.DictReader(stream)}
    with sqlite3.connect((CONNECTOR.parent/"media_ledger.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        db.row_factory=sqlite3.Row
        ids={r["request_id"] for r in [*takes,*sources["stems"]]}
        receipts={rid:db.execute("select * from media_ledger where id=? and phase='done' and kind='music'",(rid,)).fetchone() for rid in ids}
    for row in takes:
        native=receipts[row["request_id"]]
        register=registered.get(row["asset_id"],{})
        if not native or native["upstream_id"]!=row["upstream_id"] or register.get("status")!="usable":
            raise ValueError(f"Missing completed music job or usable vault entry: {row['id']}")
        master=Path(row["file"]).resolve(strict=True)
        stored=read_plan(row["receipt"])
        form=read_plan(row["composer_evidence"])
        song=next((s for s in form["songs"] if s["id"]==row["song_id"]),{})
        archive=(vault["base_dir"]/register["rel_path"]).resolve(strict=True)
        if not (archive.is_relative_to(vault["music_pool_dir"].resolve())
            and archive==Path(row["vault_file"]).resolve() and register["model"]==form["selected_model"]==MODEL
            and form["instrumental"] is True and native["upstream_id"]==stored["upstream_id"]==form["job_id"]
            and stored["id"]==row["request_id"] and str(master) in song.get("files",[])
            and str(master) in json.loads(native["files"]) and str(master) in stored["files"]
            and register["sha256"]==row["sha256"]==compute_sha256(master)==compute_sha256(archive)
            and int(register["credits_used"])==native["before"]-native["after"]==row["credits"]):
            raise ValueError(f"Music source differs from its official song or vault record: {row['id']}")
    validated={}
    masters={row["sha256"] for row in takes}
    for stem in sources["stems"]:
        parent=by_id.get(stem["track_id"])
        native=receipts[stem["request_id"]]
        package=Path(stem["archive"]).resolve(strict=True)
        vault_package=Path(stem["vault_archive"]).resolve(strict=True)
        member=stem["native_member"]
        if not (parent and native and native["upstream_id"]==parent["song_id"]==stem["song_id"]
                and parent["asset_id"]==stem["parent_asset_id"] and str(package) in json.loads(native["files"])
                and stem.get("source")=="Flow Music Get stems" and stem.get("model")==MODEL
                and Path(member).stem==stem["role"] and stem["sha256"] not in masters and stem["native_sha256"] not in masters
                and vault_package.is_relative_to(Path(parent["vault_file"]).parent/(parent["asset_id"]+"_stems"))):
            raise ValueError("Stem provenance differs from the parent song's Get stems receipt")
        if package not in validated:
            if not compute_sha256(package)==stem["archive_sha256"]==compute_sha256(vault_package):
                raise ValueError("Get stems export does not match the archived provider ZIP")
            validated[package]=stem["archive_sha256"]
        if validated[package]!=stem["archive_sha256"]:
            raise ValueError("Inconsistent archive hashes")
        with zipfile.ZipFile(package) as zipped, zipped.open(member) as source:
            digest=hashlib.file_digest(source,"sha256").hexdigest()
        path=Path(stem["native_file"])
        if not digest==stem["native_sha256"]==compute_sha256(path) or compute_sha256(stem["file"])!=stem["sha256"]:
            raise ValueError(f"Stem does not match its native ZIP member: {member}")
        if path.suffix.lower()==".wav":
            if digest!=stem["sha256"]:
                raise ValueError(f"Native WAV has been replaced: {member}")
        else:
            def pcm_hash(file):
                return ff("-i",file,"-map","0:a:0","-ar",RATE,"-c:a","pcm_s24le","-f","hash","-hash","sha256","-").strip()
            if pcm_hash(path)!=pcm_hash(stem["file"]):
                raise ValueError(f"Stem WAV differs after decoding native member: {member}")


def program(plan, sources, narration, folder):
    verified_sources(plan,sources)
    from flow_soundtrack_qa import scan_instrumentals
    voice_check=folder/"voice_qa.json"
    with _ledger_lock({"base_dir":folder,"is_cloud_vault":False}):
        scan_instrumentals([Path(row["file"]) for row in sources["tracks"]], voice_check)
        report=render(plan,sources,Path(narration),folder)
        report["voice_qa"]=str(voice_check)
        save_json(folder/"mix_audit.json",report)
    return report


def act_bed(plan, takes, count, narration_lufs, tmp):
    bed = np.zeros((count,2),np.float32)
    acts = plan["acts"]
    report=[]
    for i,act in enumerate(acts):
        lo,hi = act["start_frame"]*FRAME,act["end_frame"]*FRAME
        # Start the new theme on the cut. The preceding theme decays under its opening.
        fadein = min(RATE//3, (hi-lo)//3) if i else min(RATE//5,(hi-lo)//3)
        after = min(RATE//3, (acts[i+1]["end_frame"]*FRAME-hi)//3) if i+1<len(acts) else 0
        n=hi-lo+after
        row=takes[act["id"]]
        canonical=tmp/"act.wav"
        canonical.unlink(missing_ok=True)
        total=flow_audio._decode(row["file"],canonical)
        skip=opening_trim(canonical)
        if skip:
            trimmed=tmp/"act-opening-trim.wav"
            ff("-i",canonical,"-af",f"atrim=start_sample={skip},asetpts=N/SR/TB","-c:a","pcm_s24le",trimmed)
            canonical=trimmed
            total-=skip
        graph,loop=flow_audio._loop_filter(canonical,total,n)
        graph.append(f"[start]atrim=end_sample={n}[out]")
        raw=ff("-i",canonical,"-filter_complex",";".join(graph),"-map","[out]","-ar",RATE,"-ac","2","-f","f32le","-")
        x=np.frombuffer(raw,"<f4").reshape(-1,2).copy()
        if len(x)!=n or peak(x)<1e-5:
            raise ValueError(f"Insufficient material in {act['id']}")
        source_lufs=flow_audio.loudness(canonical)[0]
        gain=narration_lufs+BED_RELATIVE_TO_NARRATION_DB-source_lufs
        x*=db(gain)
        x[:fadein]*=edges(fadein)[:,None]
        tail=after or min(RATE//2,n//3)
        x[-tail:]*=edges(tail)[::-1,None]
        bed[lo:hi+after]+=x
        report.append(dict(id=act["id"],file=row["file"],sha256=row["sha256"],range_samples=[lo,hi],
                           source_lufs=source_lufs,gain_db=gain,skipped_quiet_leadin_samples=skip,
                           crossfade_to_next_samples=after,loop=loop))
    return bed,report


def apply_automation(bed, plan, windows):
    gain=np.ones(len(bed),np.float32)
    pauses=[]
    for pause in plan.get("pauses",[]):
        lo,hi=pause["start_sample"],pause["end_sample"]
        if hi-lo<.40*RATE:
            continue
        ramp=min(RATE//16,(hi-lo)//3)
        amount=db(2)-1
        gain[lo:hi]=1+amount
        gain[lo:lo+ramp]=1+amount*edges(ramp)
        gain[hi-ramp:hi]=1+amount*edges(ramp)[::-1]
        pauses.append([lo,hi])
    drops=[]
    for drop in plan["drops"]:
        lo,hi=drop["start_frame"]*FRAME,drop["end_frame"]*FRAME
        amount=db(drop.get("depth_db",-18))
        ramp=min(RATE//16,lo)
        release=min(RATE//5,len(gain)-hi)
        if ramp:
            gain[lo-ramp:lo]=np.linspace(gain[lo-ramp],amount,ramp,dtype=np.float32)
        gain[lo:hi]=amount
        if release:
            gain[hi:hi+release]=np.linspace(amount,gain[hi+release-1],release,dtype=np.float32)
        drops.append(dict(samples=[lo,hi],plateau_db=round(20*math.log10(float(gain[lo:hi].max())),5),
                          lead_ramp_samples=ramp,release_samples=release))
    for lo,hi in windows:
        ramp=min(RATE//8,lo)
        if ramp:
            gain[lo-ramp:lo]*=edges(ramp)[::-1]
        ramp=min(RATE//8,len(gain)-hi)
        if ramp:
            gain[hi:hi+ramp]*=edges(ramp)
    bed*=gain[:,None]
    mute_windows(bed,windows)
    return {"breaths_plus_2db_sample_ranges":pauses,"drops":drops}


def role_types(role):
    s=role.casefold()
    if any(k in s for k in ("vocal","voice","人声","人聲","歌声","歌聲")):
        return []
    if any(k in s for k in ("drum","perc","brush","rhythm","鼓","打击","打擊")):
        return ["low","click","swell"]
    if any(k in s for k in ("bass","contrabass","低音","贝斯","貝斯")):
        return ["low"]
    if any(k in s for k in ("marimba","wood","mallet","马林巴","木质","木質")):
        return ["click"]
    return []


FILTERS = {"low":"highpass=f=36,lowpass=f=420:p=2",
           "click":"highpass=f=420,lowpass=f=3000:p=2",
           "swell":"highpass=f=1050,lowpass=f=5100:p=2"}


def stem_slices(stems, kinds):
    """Rank isolated native attacks with enough band energy; retain multiple performances."""
    ranked=defaultdict(list)
    hop=480
    for row in stems:
        for kind in role_types(row["role"]):
            if kind not in kinds:
                continue
            signal=floats(row["file"],FILTERS[kind])
            chunks=signal[:len(signal)//hop*hop].reshape(-1,hop,2)
            if len(chunks)<10:
                continue
            power=np.sqrt(np.einsum("ijk,ijk->i",chunks,chunks)/(2*hop))
            if power.max()<.00015:
                continue
            floor=max(.0001,float(np.quantile(power,.3)))
            prior=np.convolve(np.pad(power,(5,0)),np.ones(5)/5,mode="valid")[:-1]
            rise=np.maximum(0,power-prior)
            rank=rise/(prior+floor)**.55
            rank[:2]=0
            segment_len=int(RATE*{"low":.33,"click":.14,"swell":.48}[kind])
            best=[]
            for index in np.argsort(rank)[::-1]:
                if rank[index]<=0:
                    break
                block=int(index)
                start=(block-1)*hop
                if start+segment_len>len(signal) or any(abs(block-b)<30 for b in best):
                    continue
                if power[index]<max(.00015,.055*float(power.max())):
                    continue
                cut=signal[start:start+segment_len].copy()
                # A low, warm thump or a woody, rolled-off knock; reject narrow bell-like ringing.
                mono=cut[:min(len(cut),4096)].mean(axis=1)
                spectrum=np.abs(np.fft.rfft(mono*np.hanning(len(mono))))**2
                frequencies=np.fft.rfftfreq(len(mono),1/RATE)
                total=float(spectrum.sum())
                if total<=0:
                    continue
                dominant=float(frequencies[int(spectrum.argmax())])
                band=float(spectrum[(frequencies>dominant*.92)&(frequencies<dominant*1.08)].sum()/total)
                if kind!="low" and (spectrum[frequencies>1600].sum()>.70*total or (dominant>900 and band>.64)):
                    continue
                if peak(cut)<.0003:
                    continue
                best.append(block)
                score=float(rank[index])/max(float(power.max()),.0001)**.45
                ranked[kind].append((score,cut,{"file":row["file"],"sha256":row["sha256"],"role":row["role"],
                    "track_id":row["track_id"],"slice_start_sample_48k":start,"slice_end_sample_48k":start+segment_len,
                    "filter":FILTERS[kind],"dominant_hz":round(dominant),
                    "spectral_centroid_hz":round(float(np.dot(frequencies,spectrum)/total))}))
                if len(best)==5:
                    break
    for kind in kinds:
        if not ranked[kind]:
            raise ValueError(f"No suitable organic {kind} transient in official stems: {[s['role'] for s in stems]}")
        ranked[kind].sort(key=lambda item:item[0], reverse=True)
    return ranked


def place_hits(plan, stems, voice, windows):
    hits=np.zeros_like(voice)
    events=plan["hits"]
    choices=stem_slices(stems,{e["type"] for e in events})
    used=defaultdict(int)
    timeline=[]
    for event in events:
        kind=event["type"]
        frame=event["frame"]
        anchor=frame*FRAME
        pool=choices[kind][:8]
        _,clip,provenance=pool[used[kind]%len(pool)]
        used[kind]+=1
        # The strongest early attack lands inside the requested frame. Trim later
        # attacks so that one stem excerpt contributes one gesture.
        clip=clip*np.linspace(1,0,len(clip),dtype=np.float32)[:,None]**1.45
        pk=int(np.abs(clip).max(axis=1).argmax())
        attack=min(192,pk)
        sample=clip[pk-attack:].copy()
        sample[:attack]*=edges(attack)[:,None]
        if kind=="swell":
            # Reverse the native brush decay into the cue. A brand boundary removes
            # the preroll; give that one downbeat a fresh, short fade from digital zero.
            tail=sample[attack:]
            rev=tail[::-1].copy()
            rev*=edges(len(rev))[:,None]**2
            sample=np.concatenate((rev[:-1],tail))
            start=anchor-len(rev)+1
            block_end=max([hi for _,hi in windows if hi<=anchor]+[0])
            if anchor==block_end:
                # The ident owns every preceding sample. Start the breath on this
                # frame and let the real reversed decay bloom after the boundary.
                length=min(round(.045*RATE),len(rev)-1)
                rise=rev[-length-1:-1]*edges(length)[:,None]
                sample=np.concatenate((rise,tail))
                start=anchor
            elif start<block_end:
                sample=sample[block_end-start:].copy()
                start=block_end
            alignment="swell landing" if start<anchor else "post-brand onset"
        else:
            previous_brand_end=max([hi for _,hi in windows if hi<=anchor]+[0])
            start=max(previous_brand_end,anchor-attack)
            alignment="attack peak"
        if start<0:
            sample=sample[-start:]
            start=0
        end=min(len(voice),start+len(sample))
        sample=sample[:end-start]
        local=voice[max(0,anchor-RATE):min(len(voice),anchor+RATE)]
        voice_peak=peak(local) or peak(voice)
        if not voice_peak:
            raise ValueError("Narration has no signal")
        # Scale the incident cue below its immediate narration reference.
        upper=voice_peak*db(HIT_RELATIVE_TO_VOICE_DB[kind])
        sample*=upper/max(1e-10,peak(sample))
        hits[start:end]+=sample
        mark=start+int(np.abs(sample).max(axis=1).argmax())
        measured = mark
        if alignment=="post-brand onset":
            above=np.flatnonzero(np.abs(sample).max(axis=1)>=peak(sample)*.03)
            measured=start+int(above[0])
        if measured//FRAME!=frame or any(lo<=measured<hi for lo,hi in windows):
            raise ValueError(f"{kind} cue missed its picture frame {frame}: measured {measured}")
        timeline.append(dict(**event,anchor_sample=anchor,alignment=alignment,placed_start_sample=start,
            placed_end_sample=end,peak_sample=mark,peak_frame=mark//FRAME,observed_anchor_sample=measured,
            anchor_frame_error=measured//FRAME-frame,
            local_voice_peak=voice_peak,hit_peak=peak(sample),peak_relative_to_voice_db=20*math.log10(peak(sample)/voice_peak),
            **provenance))
    mute_windows(hits,windows)
    return hits,timeline


def measures(path, precise=False):
    integrated, peak_db=flow_audio.loudness(path)
    if precise:
        log=flow_audio._command(["ffmpeg","-nostdin","-hide_banner","-nostats","-i",path,"-map","0:a:0",
            "-af","loudnorm=I=-16:TP=-1.1:LRA=11:print_format=json","-f","null","-"]).stderr
        raw,_=json.JSONDecoder().raw_decode(log[log.rfind("{"):])
        return {"integrated_lufs":float(raw["input_i"]),"true_peak_dbtp":float(raw["input_tp"]),
                "ebur128_integrated_lufs":integrated,"ebur128_true_peak_dbtp":peak_db}
    return {"integrated_lufs":integrated,"true_peak_dbtp":peak_db}


def master(body, slots, count, tmp):
    metrics=measures(body)
    gain=-16-metrics["integrated_lufs"]
    ceiling=-1.8
    pcm=tmp/"master_audio.wav"
    aac=tmp/"master_audio.m4a"
    brands=[]
    for slot in slots:
        src=slot["file"]
        gain_db=-16-measures(src)["integrated_lufs"]
        data=ff("-i",src,"-map","0:a:0","-af",f"volume={gain_db:.4f}dB:precision=double",
                "-ar",RATE,"-ac",2,"-f","s24le","-")
        lo,hi=slot["start_frame"]*FRAME,slot["end_frame"]*FRAME
        if len(data)!=(hi-lo)*6:
            raise ValueError(f"Package length differs from picture: {src}")
        brands.append((lo,hi,data,{"file":str(src),"sha256":compute_sha256(src),"gain_db":gain_db,"samples":[lo,hi]}))
    for attempt in range(4):
        filt=(f"volume={gain:.4f}dB:precision=double,aresample=192000,"
              f"alimiter=limit={db(ceiling):.8f}:attack=5:release=50:level=0:latency=1,"
              f"aresample=48000,atrim=end_sample={count}")
        data=bytearray(ff("-i",body,"-af",filt,"-ar",RATE,"-ac",2,"-f","s24le","-"))
        if len(data)!=count*6:
            raise ValueError("Limited master length is incorrect")
        for lo,hi,raw,_ in brands:
            data[lo*6:hi*6]=raw
        with wave.open(str(pcm),"wb") as out:
            out.setparams((2,3,RATE,count,"NONE","not compressed"))
            out.writeframes(data)
        del data
        ff("-i",pcm,"-c:a","aac","-b:a","320k","-movie_timescale",RATE,"-movflags","+faststart",aac)
        pm,am=measures(pcm,precise=True),measures(aac,precise=True)
        if all(abs(r["integrated_lufs"]+16)<=.20001 and r["true_peak_dbtp"]<=-1.1 for r in (pm,am)):
            break
        gain+=-16-(pm["integrated_lufs"]+am["integrated_lufs"])/2
        ceiling-=max(0,max(am["true_peak_dbtp"],pm["true_peak_dbtp"])+1.3)
    else:
        raise ValueError(f"PCM / AAC outside mastering targets: {pm}, {am}")
    decoded=len(floats(aac))
    with wave.open(str(pcm),"rb") as check:
        assert check.getnframes()==decoded==count
        for lo,hi,raw,_ in brands:
            check.setpos(lo)
            if check.readframes(hi-lo)!=raw:
                raise ValueError("Calibrated brand packaging is not bit-identical")
    return {"pcm":pm,"aac":am,"body":metrics,"body_gain_db":gain,"limiter_ceiling_db":ceiling,
            "limiter_oversampling":4,"aac_target_bitrate":320000,"aac_decoded_samples":decoded,
            "pcm_samples":count,"brand_windows_bit_identical":True,"original_branding":[b[-1] for b in brands]}


def render(plan, sources, narration, folder):
    count=plan["total_frames"]*FRAME
    windows=[(r["start_frame"]*FRAME,r["end_frame"]*FRAME) for r in plan["packaging"]]
    voice=floats(narration)
    original_count=len(voice)
    if original_count>count or (original_count<count-FRAME and not any(lo<=original_count<hi==count for lo,hi in windows)):
        raise ValueError("Narration length differs from picture outside its final packaging")
    if original_count<count:
        voice=np.pad(voice,((0,count-original_count),(0,0)))
    for lo,hi in windows:
        if np.any(voice[lo:hi]):
            raise ValueError("Clean narration must be silent in the reserved packaging windows")
    # Write a verified set in a private workspace first. Commit the audit last.
    caps={r["id"]:r for r in sources["tracks"]}
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder,prefix=".mix-") as name:
        tmp=Path(name)
        voicefile=tmp/"voice.wav"
        save_wave(voicefile,voice)
        bed,traces=act_bed(plan,caps,count,flow_audio.loudness(voicefile)[0],tmp)
        dynamics=apply_automation(bed,plan,windows)
        pre=tmp/"music-pre.wav"
        save_wave(pre,bed)
        del bed
        # Give FFmpeg's two-input framesync a final full block from both streams.
        # Its shorter tail buffer can otherwise discard the last partial input block.
        graph=(f"[0:a]equalizer=f=380:t=q:w=1.0:g=2.0,equalizer=f=1800:t=q:w=1.2:g=-1.8,"
               f"apad=pad_len={RATE},asetnsamples=n={FRAME}[eq];"
               f"[1:a]apad=pad_len={RATE},asetnsamples=n={FRAME}[key];[eq][key]"
               f"sidechaincompress=threshold=0.03:ratio=1.8:attack=18:release=255:makeup=1,atrim=end_sample={count}[bed]")
        duck=tmp/"duck.wav"
        ff("-i",pre,"-i",voicefile,"-filter_complex",graph,"-map","[bed]","-c:a","pcm_f32le",duck)
        bed=floats(duck).copy()
        hits,cues=place_hits(plan,sources["stems"],voice,windows)
        mute_windows(bed,windows)
        stems={}
        for name_,x in (("score_bed.wav",bed),("score_hits.wav",hits)):
            save_wave(tmp/name_,x,"pcm_s24le")
            # Verify the archived stems after quantization, including zeros at both boundaries.
            with wave.open(str(tmp/name_)) as check:
                if check.getnframes()!=count:
                    raise ValueError(f"{name_} decoded to {check.getnframes()} samples, expected {count}")
                for lo,hi in windows:
                    check.setpos(lo)
                    if any(check.readframes(hi-lo)):
                        raise ValueError(f"Nonzero score in package: {name_}")
                if name_=="score_hits.wav":
                    for cue in cues:
                        lo,hi=cue["placed_start_sample"],cue["placed_end_sample"]
                        if any(other is not cue and other["placed_start_sample"]<hi and other["placed_end_sample"]>lo for other in cues):
                            cue["bus_observation"]="overlapping cues; individual pre-sum measurement"
                            continue
                        check.setpos(lo)
                        b=np.frombuffer(check.readframes(hi-lo),np.uint8).reshape(-1,2,3).astype(np.int32)
                        vals=(b[:,:,0] | b[:,:,1]<<8 | b[:,:,2]<<16)
                        amplitude=np.abs((vals ^ (1<<23))-(1<<23)).max(axis=1)
                        idx=(np.flatnonzero(amplitude>=amplitude.max()*.03)[0]
                             if cue["alignment"]=="post-brand onset" else amplitude.argmax())
                        actual=lo+int(idx)
                        if actual//FRAME!=cue["frame"] or amplitude.max()==0:
                            raise ValueError(f"Exported cue missed frame {cue['frame']} at sample {actual}")
                        cue["exported_bus_anchor_sample"]=actual
                        cue["exported_bus_frame_error"]=actual//FRAME-cue["frame"]
            stems[name_]={"file":str(folder/name_),"sha256":compute_sha256(tmp/name_),"brand_samples_all_zero":True}
        body=tmp/"body.wav"
        score_peak=peak(bed+hits)
        save_wave(body,voice+bed+hits)
        del bed,hits,voice
        mastering=master(body,plan["packaging"],count,tmp)
        body_gain=mastering["body_gain_db"]
        if score_peak*db(body_gain)>=1:
            raise ValueError("Music-and-hits solo would clip at the mastered program gain")
        solo=tmp/"score_music_and_hits.wav"
        ff("-i",tmp/"score_bed.wav","-i",tmp/"score_hits.wav","-filter_complex",
           f"amix=inputs=2:normalize=0,volume={body_gain:.4f}dB:precision=double","-c:a","pcm_s24le",solo)
        solo_levels=measures(solo,precise=True)
        archive={"source_narration":{"file":str(Path(narration).resolve()),"sha256":compute_sha256(narration),
                    "samples_before_tail_pad":original_count,"tail_pad_samples":count-original_count},
                 "sample_rate":RATE,"fps":30,"total_frames":plan["total_frames"],"total_samples":count,
                 "acts":traces,"ducking":{"key":"clean narration","threshold":.03,"ratio":1.8,"attack_ms":18,
                     "release_ms":255,"makeup":1,"low_mid_hz":380,"low_mid_gain_db":2.0,"low_mid_q":1.0,
                     "midrange_hz":1800,"midrange_gain_db":-1.8,"midrange_q":1.2,
                     "bed_relative_to_narration_db":BED_RELATIVE_TO_NARRATION_DB},
                 "automation":dynamics,"hit_points":cues,"mix_stems":stems,"master":mastering,
                 "score_sources":sources,"outputs":{}}
        archive["music_and_hits_at_master_gain"]={**solo_levels,"body_gain_db":body_gain}
        for filename in ("master_audio.wav","master_audio.m4a","score_bed.wav","score_hits.wav",solo.name):
            archive["outputs"][filename]={"file":str(folder/filename),"sha256":compute_sha256(tmp/filename)}
            os.replace(tmp/filename,folder/filename)
    return archive


def arguments(p):
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--timing",type=Path,required=True,help="Narration word timing JSON")
    p.add_argument("--narration",type=Path,required=True,help="Clean, unscored narration")
    p.add_argument("--episode",help="R6.4 jobs subdirectory; defaults to the plan's episode directory")
    p.add_argument("--output-dir",type=Path,help="Score working folder inside the episode job")
    p.add_argument("--sources",type=Path,help="Resume an existing official Lyria WAV/stems manifest")
    p.set_defaults(handler=run)


def prepare(args):
    from flow_score_plan import build
    from flow_soundtrack_qa import self_check as check_vocal_model
    file=args.plan.resolve(strict=True)
    episode=args.episode or (file.relative_to(JOBS).parts[0] if file.is_relative_to(JOBS) else file.parent.name)
    root=job_dir(episode)
    folder=(args.output_dir or root/"soundtrack_v2").resolve()
    if not folder.is_relative_to(root) or folder==root:
        raise ValueError("Soundtrack workspace must be a subfolder of the episode job.")
    narration=args.narration.resolve(strict=True)
    timing=read_plan(args.timing)
    plan=build(read_plan(file),timing)
    expected=timing.get("dry_voice",{}) if isinstance(timing,dict) else {}
    if isinstance(expected,dict) and expected.get("sha256") and compute_sha256(narration)!=expected["sha256"]:
        raise ValueError("Narration differs from the track identified in the word timings")
    count=plan["total_frames"]*FRAME
    if any(x in narration.name.lower() for x in ("全片_bgm","全片_sfx","口播+bgm","master_audio","score_bed","score_hits","score_music_and_hits")):
        raise ValueError("Use the clean narration recording")
    voice=floats(narration)
    if peak(voice)<1e-6:
        raise ValueError("Narration is silent")
    for slot in plan["packaging"]:
        path=(file.parent/slot["file"]).resolve(strict=True)
        slot["file"]=str(path)
        lo,hi=slot["start_frame"]*FRAME,slot["end_frame"]*FRAME
        if len(floats(path))!=hi-lo or np.any(voice[lo:hi]):
            raise ValueError(f"Branding or narration does not fit the picture interval: {path}")
    if len(voice)>count or (len(voice)<count-FRAME and not any(
        p["start_frame"]*FRAME<=len(voice)<p["end_frame"]*FRAME==count for p in plan["packaging"])):
        raise ValueError("Narration and plan lengths differ")
    if narration in [folder/n for n in ("master_audio.wav","master_audio.m4a","score_hits.wav","score_bed.wav")]:
        raise ValueError("Keep original narration separate from the score exports")
    check_vocal_model()
    folder.mkdir(parents=True,exist_ok=True)
    save_json(folder/"resolved_score.json",plan)
    return episode,folder,plan,narration


def run(args, prepared=None):
    episode,folder,plan,narration=prepared or prepare(args)
    if args.sources:
        sources=read_plan(args.sources)
    else:
        from flow_score_sources import ensure_sources
        sources=ensure_sources(episode,folder,plan["acts"])
    return program(plan,sources,narration,folder)


def self_check():
    # Aperiodic PCM test vectors exercise the DSP locally, never admitted by program() as production assets.
    JOBS.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".flow-score-check-",dir=JOBS) as name:
        tmp=Path(name)
        rng=np.random.default_rng(2026)
        take=tmp/"test-vector.wav"
        noise=rng.normal(0,.035,(RATE*3,2)).astype(np.float32)
        for ch in range(2):
            noise[:,ch]=np.convolve(noise[:,ch],np.ones(10)/10,mode="same")
        for lo in range(2400,len(noise)-6000,14000):
            noise[lo:lo+6000]*=1+5*edges(6000)[::-1,None]**3
        save_wave(take,noise,"pcm_s24le")
        source={"id":"act1","file":str(take),"sha256":compute_sha256(take)}
        sources={"tracks":[source,dict(source,id="act2")],
                 "stems":[dict(source,role="Drums",track_id="act1")]}
        voice=tmp/"voice.wav"
        spoken=np.tile(noise,(2,1))
        spoken[30*FRAME:45*FRAME]=0
        save_wave(voice,spoken,"pcm_s24le")
        brand=tmp/"brand.wav"
        save_wave(brand,noise[:15*FRAME],"pcm_s24le")
        plan={"total_frames":180,"acts":[{"id":"act1","start_frame":0,"end_frame":90},
              {"id":"act2","start_frame":90,"end_frame":180}],
              "packaging":[{"start_frame":30,"end_frame":45,"file":str(brand)}],
              "hits":[{"frame":45,"type":"swell"},{"frame":66,"type":"low"},{"frame":90,"type":"swell"},{"frame":115,"type":"click"}],
              "drops":[{"start_frame":120,"end_frame":133,"depth_db":-18}],
              "pauses":[{"start_sample":100*FRAME,"end_sample":115*FRAME}]}
        checked=render(plan,sources,voice,tmp)
        try:
            verified_sources(plan,{**sources, "tracks":[dict(r,model=MODEL) for r in sources["tracks"]]})
        except ValueError as exc:
            assert "composer evidence" in str(exc)
        else:
            raise AssertionError("Self-labelled local WAV passed the official-source gate")
        assert all(e["anchor_frame_error"]==0 and e["peak_relative_to_voice_db"] < -6.5 and
                   abs(e["peak_relative_to_voice_db"]-HIT_RELATIVE_TO_VOICE_DB[e["type"]])<.001
                   for e in checked["hit_points"])
        assert checked["automation"]["drops"][0]["plateau_db"]==-18
        solo=floats(tmp/"score_music_and_hits.wav")
        stems=floats(tmp/"score_bed.wav")+floats(tmp/"score_hits.wav")
        assert solo.shape==(checked["total_samples"],2) and not np.any(solo[30*FRAME:45*FRAME])
        assert np.max(np.abs(solo-stems*db(checked["master"]["body_gain_db"])))<=2/2**23
        return {"status":"PASS","checked_samples":checked["total_samples"],"checked_cues":len(checked["hit_points"]),
                "pcm":checked["master"]["pcm"],"aac":checked["master"]["aac"]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    if sys.argv[1:]==["--self-check"]:
        print(json.dumps(self_check()))
    else:
        arguments(p)
        print(json.dumps(run(p.parse_args()),ensure_ascii=False,indent=2))
