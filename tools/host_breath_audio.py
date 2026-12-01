"""Sample-accurate speech and room-tone editing for the shared host timeline."""
import hashlib
import math
import subprocess
from pathlib import Path

import numpy as np

RATE = 48000
FPS = 30
FRAME = RATE // FPS
FADE = RATE // 50
CELL = RATE // 200
THRESHOLD_DB = -43.0
STOP_GUARD = int(.150 * RATE)
LIMITS = {1: (.22, .34), 2: (.38, .48), 3: (.50, .65)}


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def envelope(pcm):
    signal = pcm[:len(pcm) // CELL * CELL].reshape(-1, CELL, 2)
    level = 10 * np.log10(np.maximum(np.mean(signal * signal, axis=(1,2)), 1e-14))
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(level, 2, mode='edge'), 5)
    result = np.median(windows, axis=1)
    for a,b in runs(result >= THRESHOLD_DB):
        if b-a <= 5 and np.max(result[a:b]) < THRESHOLD_DB + 4:
            result[a:b] = THRESHOLD_DB - .01
    return result


def read_pcm(source):
    cmd = ['ffmpeg','-nostdin','-v','error','-copyts','-i',str(source),'-map','0:a:0',
           '-af','aresample=48000:async=1:first_pts=0','-ac','2','-ar','48000',
           '-c:a','pcm_s24le','-f','s24le','-']
    packed=np.frombuffer(subprocess.check_output(cmd),dtype=np.uint8).reshape(-1,3)
    # Native working PCM24 decoded once. Every possible signed 24-bit integer
    # has an exact representation in float32 at this binary scale.
    value=packed[:,2].view(np.int8).astype(np.int32)<<16
    value|=packed[:,1].astype(np.int32)<<8
    value|=packed[:,0]
    samples=(value.astype(np.float32)/8388608.).reshape(-1,2)
    if len(samples) < CELL or not np.isfinite(samples).all():
        raise ValueError(f'Empty or non-finite audio: {source}')
    return samples


def stretch(pcm, count):
    """WSOLA with absolute source clock, stereo-linked search, raised-cosine overlap."""
    hop, radius = 720, 240
    n = len(pcm)
    data = np.pad(pcm, ((0,2*hop+radius),(0,0)))
    mono = data.mean(axis=1)
    out = np.zeros((count+2*hop,2),np.float32)
    ramp = (.5-.5*np.cos(np.pi*(np.arange(hop)+.5)/hop)).astype('f4')[:,None]
    max_shift = 0
    for i in range(0,count,hop):
        expected = round(i*n/count)
        low,high = max(0,expected-radius),min(n,expected+radius)
        chosen = expected
        if i and high>low:
            tail=out[i:i+hop].mean(axis=1)
            if np.max(abs(tail)) > .0001:
                region=mono[low:high+hop]
                energy=np.convolve(region*region,np.ones(hop,'f4'),mode='valid')
                corr=np.correlate(region,tail,mode='valid') / np.sqrt(np.maximum(energy,1e-10))
                chosen=low+int(np.argmax(corr))
        grain=data[chosen:chosen+2*hop]
        if i:
            out[i:i+hop] = out[i:i+hop]*(1-ramp) + grain[:hop]*ramp
        else:
            out[:hop]=grain[:hop]
        out[i+hop:i+2*hop]=grain[hop:]
        max_shift=max(max_shift,abs(chosen-expected))
    return out[:count],max_shift


def tone_sample(pcm, spans, source):
    """Choose a measured unvoiced section outside marked speech and stop-button handling."""
    end=len(pcm)-STOP_GUARD
    boundaries=sorted((max(0,a),min(end,b)) for a,b in spans)
    cursor=0
    candidates=[]
    for a,b in boundaries+[(end,end)]:
        # Search 100 ms subwindows; equal-energy quiet breaths are disfavoured by fluctuation.
        for start in range(cursor,a-4800+1,CELL*2):
            clip=pcm[start:start+4800]
            rms=np.sqrt(np.mean(clip.reshape(-1,CELL,2)**2,axis=(1,2)))
            if rms.max()<10**(-45/20) and np.min(rms)>10**(-80/20):
                candidates.append((float(rms.mean()+3*rms.std()),start))
        cursor=max(cursor,b)
    if not candidates:
        raise ValueError(f'{source}: no clean 100 ms recorded room tone before final 150 ms; supply a take with quiet pre/post-roll')
    start=min(candidates)[1]
    return start,pcm[start:start+4800]


def room(tone, count):
    """Loop a genuine room bed using 20 ms overlapping cosine fades."""
    ramp=(.5-.5*np.cos(np.pi*(np.arange(FADE)+.5)/FADE)).astype('f4')[:,None]
    out=np.empty((count,2),'f4')
    stop=min(count,len(tone));out[:stop]=tone[:stop]
    while stop<count:
        n=min(len(tone)-FADE,count-stop)
        out[stop-FADE:stop]=out[stop-FADE:stop]*(1-ramp)+tone[:FADE]*ramp
        out[stop:stop+n]=tone[FADE:FADE+n];stop+=n
    return out


def bridge(left,right,raw,tones,count):
    p,q=left['source'],right['source'];a=left['source_end_sample_48k'];b=right['source_start_sample_48k']
    if p==q:
        split=(a+b)//2
        tail=raw[p][a:split]; head=raw[q][split:b]
    else:
        tail=raw[p][a:max(a,len(raw[p])-STOP_GUARD)];head=raw[q][:b]
    ramp=(.5-.5*np.cos(np.pi*(np.arange(FADE)+.5)/FADE)).astype('f4')
    n=count*FRAME;mid=n//2
    bed1,bed2=room(tones[p][1],mid+FADE//2),room(tones[q][1],n-mid+FADE//2)
    floor=np.concatenate([bed1[:-FADE],bed1[-FADE:]*(1-ramp[:,None])+bed2[:FADE]*ramp[:,None],bed2[FADE:]])
    result=floor.copy()
    # Preserve real sentence tails, inhalations and line pickups at the two outer edges.
    for recording,reverse in ((tail,False),(head[::-1],True)):
        view=result[::-1] if reverse else result
        k=min(n//2,len(recording))
        if not k:continue
        gain=np.ones(k,'f4');fade=min(k,FADE)
        gain[-fade:]=(.5+.5*np.cos(np.pi*(np.arange(fade)+.5)/fade))
        view[:k]=view[:k]*(1-gain[:,None])+recording[:k]*gain[:,None]
    # On an automatically muted phone a small continuous room floor prevents hard digital silence.
    gain=np.ones(n,'f4');gain[:FADE]=ramp;gain[-FADE:]=1-ramp
    result+=floor*.65*gain[:,None]
    # Keep the last/first native speech samples intact. Match the adjacent bed's
    # endpoints on its own side of the edit with a 20 ms raised-cosine taper.
    result[:FADE]+=(left['signal'][-1]-result[0])*(1-ramp[:,None])
    result[-FADE:]+=(right['signal'][0]-result[-1])*ramp[:,None]
    return result


def prepare(rows,raw,speed):
    spans=[]
    for i,row in enumerate(rows):
        p=row['source'];size=len(raw[p]);ss=round(row['start']*RATE);se=round(row['end']*RATE)
        if not 0<=ss<se<=size:
            raise ValueError(f'Sentence {i+1} outside source audio: {p}')
        safe_end=size-STOP_GUARD
        if ss>=safe_end or (se>safe_end and i+1<len(rows) and rows[i+1]['source']==p):
            raise ValueError(f'Sentence {i+1}: a complete sentence or following gap falls in the protected phone-stop tail')
        if se>safe_end and not row.get('reviewed_voiced_tail'):
            raise ValueError(f'Sentence {i+1}: marked speech enters the final 150 ms. Verify the original recording; '
                             'set reviewed_voiced_tail=true only if those samples contain required clean speech.')
        # Even when the last voiced syllable is verified, never borrow post-roll
        # from the phone handling zone for a quiet shoulder or a room-tone bed.
        left_limit=max(0,ss-round(.075*RATE));right_limit=max(se,min(safe_end,se+round(.075*RATE)))
        if i and rows[i-1]['source']==p:
            prev=round(rows[i-1]['end']*RATE)
            if ss<=prev:raise ValueError(f'Sentence {i+1} needs a real closed-mouth gap after its predecessor')
            left_limit=max(left_limit,(prev+ss)//2+1)
        if i+1<len(rows) and rows[i+1]['source']==p:
            nxt=round(rows[i+1]['start']*RATE)
            right_limit=min(right_limit,(nxt+se)//2-1)
        # Keep suppressed phone silence in the editable gap, not in the mandatory 1:1 speech.
        for side,origin,edge in [('head',left_limit,ss),('tail',se,right_limit)]:
            if edge<=origin:continue
            for aa,bb in runs(np.max(np.abs(raw[p][origin:edge]),axis=1)<1e-8):
                if bb-aa>=CELL:
                    if side=='head': left_limit=max(left_limit,origin+int(bb)-1)
                    else: right_limit=min(right_limit,origin+int(aa)+1)
        pa=max(left_limit,ss-2160);pb=min(right_limit,se+2160)
        a,b=pa,pb
        if speed==1.0:
            options=[]
            for frames in range(max(1,math.ceil((se-ss)/FRAME)),(right_limit-left_limit)//FRAME+1):
                n=frames*FRAME
                lo=max(left_limit,se-n);hi=min(ss,right_limit-n)
                if lo<=hi:
                    a=min(hi,max(lo,round((pa+pb-n)/2)));b=a+n
                    options.append(((a-pa)**2+(b-pb)**2,a,b))
            if not options:raise ValueError(f'Sentence {i+1}: missing quiet shoulder for an integer-frame PCM copy; verify speech annotations')
            _,a,b=min(options)
        n=max(1,round((b-a)/(FRAME*speed)))
        speech=raw[p][a:b]
        if speed==1.0:
            if len(speech)!=n*FRAME:raise ValueError('PCM clock disagreement')
            signal,shift=speech,0
        else:
            signal,shift=stretch(speech,n*FRAME)
        spans.append(dict(source=p,source_start_sample_48k=a,source_end_sample_48k=b,first=ss,last=se,
                          frames=n,signal=signal,max_search_displacement_samples=shift))
    return spans


def gap_parts(left,right,n,raw,tones):
    p,q=left['source'],right['source'];a=left['source_end_sample_48k']/RATE;b=right['source_start_sample_48k']/RATE
    if p==q:return [(p,a,b,n)]
    tail=max(0,min(len(raw[p])/RATE-.15-a,n/FPS*.75));head=min(b,n/FPS*.75)
    split=round(n*tail/(tail+head)) if tail+head else 0
    if tail<.012:split=0
    if head<.012:split=n
    if split and tail<.012:
        a=tones[p][0]/RATE;tail=len(tones[p][1])/RATE
    return [(p,a,a+tail,split),(q,b-head,b,n-split)]


def assemble(rows,raw,tones,spans,corrections):
    segments=[];windows=[];pieces=[];cursor=0;gap_rows=[]
    def add(p,a,b,n,kind,**fields):
        nonlocal cursor
        if n<=0:return
        if a>=b:raise ValueError(f'No source interval for {kind} {p}')
        segments.append(dict(source=p,source_start=a,source_end=b,kind=kind,start_frame=cursor,end_frame=cursor+n,**fields))
        cursor+=n
    for i,(row,s) in enumerate(zip(rows,spans)):
        p=s['source'];a=s['source_start_sample_48k'];b=s['source_end_sample_48k'];n=s['frames']
        start=cursor;pieces.append(s['signal'])
        add(p,a/RATE,b/RATE,n,'speech',sentence=i+1,source_start_sample_48k=a,source_end_sample_48k=b,
            max_search_displacement_samples=s['max_search_displacement_samples'])
        window=dict(sentence=i+1,source=p,raw_start_sec=s['first']/RATE,raw_end_sec=s['last']/RATE,
                    start_sec=(start+n*(s['first']-a)/(b-a))/FPS,end_sec=(start+n*(s['last']-a)/(b-a))/FPS)
        windows.append(window)
        if i+1==len(rows):continue
        following=spans[i+1];level=row['level'];lo,hi=LIMITS[level]
        shoulders=(b-s['last'])*n/(b-a)/FPS+(following['first']-following['source_start_sample_48k'])*following['frames']/(following['source_end_sample_48k']-following['source_start_sample_48k'])/FPS
        count=max(2,round(((lo+hi)/2-shoulders)*FPS)+corrections[i])
        pieces.append(bridge(s,following,raw,tones,count))
        gap_rows.append(dict(after=i+1,level=level,min_sec=lo,max_sec=hi,target_sec=(lo+hi)/2))
        for name,sa,sb,length in gap_parts(s,following,count,raw,tones):
            add(name,sa,sb,length,'gap',after=i+1)
    return np.concatenate(pieces),segments,windows,gap_rows


def write_wav(path,samples):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','f32le','-ac','2','-ar','48000','-i','-',
                    '-c:a','pcm_s24le',str(path)],input=samples.astype('<f4',copy=False).tobytes(),check=True)


def check_gaps(samples,windows,rows):
    levels=envelope(samples)
    quiet=runs(levels<THRESHOLD_DB)*CELL
    for i,r in enumerate(rows):
        previous,following=windows[i:i+2]
        center=(previous['end_sec']+following['start_sec'])/2*RATE
        options=[(a,b) for a,b in quiet if a<=center<=b]
        if not options:raise ValueError(f'Gap {i+1}: no sustained unvoiced valley at the marked boundary')
        a,b=options[0];duration=(b-a)/RATE
        z=runs(np.max(np.abs(samples[a:b]),axis=1)==0)
        longest=int(np.max(z[:,1]-z[:,0])) if len(z) else 0
        if longest>=CELL:
            raise ValueError(f'Gap {i+1} contains {longest/RATE*1000:.2f} ms of digital silence; check original voice boundaries/room tone')
        r.update(measured_start_sec=a/RATE,measured_end_sec=b/RATE,measured_ms=round(duration*1000),longest_digital_zero_samples=longest)
        previous['measured_end_sec']=a/RATE;following['measured_start_sec']=b/RATE


def render_audio(rows,raw,speed,folder):
    spans=prepare(rows,raw,speed)
    tones={}
    if len(rows)>1:
        for p,data in raw.items():
            intervals=[(s['first'],s['last']) for s in spans if s['source']==p]
            tones[p]=tone_sample(data,intervals,p)
    corrections=[0]*max(0,len(rows)-1)
    path=folder/'narration.wav'
    for trial in range(8):
        y,segments,windows,gaps=assemble(rows,raw,tones,spans,corrections)
        write_wav(path,y);out=read_pcm(path)
        if len(out)!=len(y):raise ValueError('Decoded WAV length differs from frame schedule')
        check_gaps(out,windows,gaps)
        failed=[(i,g) for i,g in enumerate(gaps) if not g['min_sec']-.000001<=g['measured_ms']/1000<=g['max_sec']+.000001]
        if not failed:break
        for i,g in failed:
            delta=(g['target_sec']-g['measured_ms']/1000)*FPS
            corrections[i]+=round(delta) or (1 if delta>0 else -1)
    else:raise ValueError(f'Could not converge to requested gap ranges: {failed}')
    # Compare the exported signed PCM24 track to independently quantized native source slices.
    if speed==1.0:
        contents=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),
                                          '-map','0:a:0','-c:a','copy','-f','s24le','-'])
        if len(contents)!=len(y)*6:raise ValueError('Decoded stereo PCM24 sample count mismatch')
        for s,seg in zip(spans,(part for part in segments if part['kind']=='speech')):
            a=s['source_start_sample_48k'];b=s['source_end_sample_48k']
            native=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-','-f','s24le','-'],input=raw[s['source']][a:b].tobytes())
            if native!=contents[seg['start_frame']*FRAME*6:seg['end_frame']*FRAME*6]:
                raise ValueError(f"Sentence {seg['sentence']} failed exported PCM24 identity check")
            seg['pcm24_sha256']=hashlib.sha256(native).hexdigest()
    return dict(speed=speed,fps=FPS,total_frames=segments[-1]['end_frame'],segments=segments,sentence_windows=windows,
                actual_gaps=gaps,wsola_calls=len(spans) if speed!=1.0 else 0,
                room_tone={p:{'start_sample_48k':t,'samples':len(clip)} for p,(t,clip) in tones.items()})

