"""Create an episode's one timestamped presenter master and edited stereo narration.

python tools/host_breath_cut.py --config host-breath.json --output-dir jobs/episode
Each ordered sentence specifies source, start, end (original PTS seconds), optional
page and emphasis_after. Optional emphasis_after is a list of one-based sentence IDs.
For a verified word ending in the final 150 ms of the recording, that sentence
may specify reviewed_voiced_tail: true. Its trailing quiet shoulder remains excluded.
Optional gesture_anchors: [{"source":"take.mp4","source_frame":42}]. At --speed 1.0
the source PCM within every speech span is preserved. All pauses use output time.
"""
import argparse
from contextlib import contextmanager
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

import numpy as np

from host_breath_audio import FPS, FRAME, RATE, read_pcm, render_audio


def digest(path):
    hash_object=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1<<20),b''):hash_object.update(chunk)
    return hash_object.hexdigest()


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def probe(path, frames=False):
    fields='frame=best_effort_timestamp_time' if frames else 'stream=width,height,nb_frames,codec_name,avg_frame_rate,time_base:stream_side_data=rotation'
    result=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',fields,
                                                '-of','json',str(path)]))
    if not frames:return result['streams'][0]
    pts=np.array([float(row['best_effort_timestamp_time']) for row in result['frames']])
    if not len(pts) or not np.isfinite(pts).all() or np.any(np.diff(pts)<=0):
        raise ValueError(f'{path}: need increasing, finite video presentation timestamps')
    return pts


def load_config(path):
    config=json.loads(path.read_text(encoding='utf-8-sig'))
    inputs=config['sentences']
    if not isinstance(inputs,list) or not inputs:raise ValueError('config.sentences must be a nonempty ordered list')
    def source(value):return str((path.parent/Path(value)).resolve(strict=True))
    focus=set(config.get('emphasis_after',[]))
    if any(type(i) is not int or not 1<=i<len(inputs) for i in focus):raise ValueError('Invalid emphasis_after boundary')
    rows=[]
    for i,item in enumerate(inputs,1):
        p=source(item['source']);a,b=float(item['start']),float(item['end'])
        if not math.isfinite(a+b) or not 0<=a<b:raise ValueError(f'Invalid source PTS at sentence {i}')
        verified=item.get('reviewed_voiced_tail',False)
        if type(verified) is not bool:raise ValueError(f'Invalid reviewed_voiced_tail flag at sentence {i}')
        rows.append(dict(source=p,start=a,end=b,page=item.get('page',p),emphasis_after=item.get('emphasis_after',False),
                         reviewed_voiced_tail=verified))
    for i,(left,right) in enumerate(zip(rows,rows[1:]),1):
        transition=left['source']!=right['source'] or left['page']!=right['page']
        left['level']=3 if i in focus or left['emphasis_after'] else 2 if transition else 1
    anchors={}
    for mark in config.get('gesture_anchors',[]):
        p=source(mark['source']);idx=mark['source_frame']
        if type(idx) is not int or idx<0 or p not in {r['source'] for r in rows}:raise ValueError('Invalid gesture_anchors entry')
        anchors.setdefault(p,set()).add(idx)
    return config,rows,anchors


def frame_map(segment,pts,marks):
    start,end=segment['source_start'],segment['source_end'];n=segment['end_frame']-segment['start_frame']
    if start<pts[0]-1/FPS or end>pts[-1]+max(1/FPS,pts[-1]-pts[-2] if len(pts)>1 else 0)+1e-5:
        raise ValueError(f"Audio edit extends beyond camera coverage: {segment['source']} {start}..{end}")
    targets=start+np.arange(n)*(end-start)/n
    hi=np.minimum(np.searchsorted(pts,targets),len(pts)-1)
    lo=np.maximum(0,hi-1)
    nearest=np.where(abs(targets-pts[hi])<abs(targets-pts[lo]),hi,lo)
    gap=segment['kind']=='gap'
    flags=[]
    if not gap:
        for idx in sorted(marks):
            if idx>=len(pts):raise ValueError(f'Gesture frame {idx} is outside its source')
            if start<=pts[idx]<end:
                j=int(np.argmin(abs(targets-pts[idx])))
                if abs(targets[j]-pts[idx])*n/(end-start)>1:
                    raise ValueError(f'Gesture {idx} cannot be retained within one output frame')
                nearest[j]=idx;flags.append({'source_frame':idx,'output_frame':segment['start_frame']+j})
        if any(nearest[f['output_frame']-segment['start_frame']]!=f['source_frame'] for f in flags):
            raise ValueError('Multiple marked gestures require the same output frame; check gesture annotations or speed')
        if np.any(np.diff(nearest)<0) or (n>2 and np.any(nearest[:-2]==nearest[2:])):
            raise ValueError(f"Nonmonotone anchor or artificial three-frame hold during speech: {segment['source']}")
        error=np.abs(pts[nearest]-targets)*n/(end-start)
        if np.max(error)>1+1e-6:
            raise ValueError(f"Speech source PTS misses output clock by {np.max(error):.3f} frames: {segment['source']}")
        segment['max_native_pts_error_frames']=float(np.max(error))
    denominator=np.maximum(pts[hi]-pts[lo],1e-10)
    blend=np.clip((targets-pts[lo])/denominator,0.,1.)
    # Blend only across genuinely different native frames while slowing a quiet valley.
    do_blend=gap and (end-start)*FPS<n
    if not do_blend:lo=hi=nearest;blend=np.zeros(n)
    if gap and n>=3:
        samples=np.column_stack((lo,hi,np.rint(256*blend)))
        same=np.all(samples[1:]==samples[:-1],axis=1)
        if np.any(same[1:]&same[:-1]):
            raise ValueError(f"Three-frame hold in quiet interval: {segment['source']} {start}..{end}")
    return lo,hi,blend,flags


class Camera:
    """Read presentation-ordered camera frames with a two-frame sliding window."""
    def __init__(self, source, size):
        self.source,self.size=source,size
        self.reader=None
        self.cache={}
        self.index=-1

    def close(self):
        if self.reader is not None:
            self.reader.stdout.close()
            if self.reader.poll() is None:self.reader.terminate()
            self.reader.wait()
            self.reader=None

    def get(self,index):
        if index in self.cache:return self.cache[index]
        if self.reader is None or index<self.index:
            self.close()
            w,h=self.size
            filters=f'scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2:in_range=auto:out_range=tv,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,settb=1/30,setpts=N'
            cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',self.source,'-map','0:v:0','-an','-vf',filters,
                 '-fps_mode','passthrough','-threads','1','-pix_fmt','yuv420p','-f','rawvideo','-']
            self.reader=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            self.cache={};self.index=-1
        size=self.size[0]*self.size[1]*3//2
        while self.index<index:
            data=self.reader.stdout.read(size)
            if len(data)!=size:raise ValueError(f'{self.source}: truncated decoded video at frame {self.index+1}')
            self.index+=1;self.cache[self.index]=np.frombuffer(data,np.uint8)
            self.cache.pop(self.index-2,None)
        return self.cache[index]


def render_host(config,timeline,anchors,out):
    sources=list(dict.fromkeys(s['source'] for s in timeline['segments']))
    first=probe(sources[0]);w,h=first['width'],first['height']
    if any(abs(int(s.get('rotation',0)))%180==90 for s in first.get('side_data_list',[])):w,h=h,w
    if ('width' in config)!=('height' in config):raise ValueError('Specify both width and height or neither')
    w,h=config.get('width',w),config.get('height',h)
    if any(type(v) is not int or v<2 or v%2 for v in (w,h)):raise ValueError('width and height must be even positive integers')
    pts={p:probe(p,frames=True) for p in sources}
    for p,marks in anchors.items():
        if max(marks)>=len(pts[p]):raise ValueError(f'{p}: invalid gesture frame')
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{w}x{h}','-r','30',
         '-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','16','-threads','3','-bf','0','-g','30',
         '-color_range','tv','-video_track_timescale','30000','-movflags','+faststart',str(out)]
    written=0;used_marks={}
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        try:
            for p,segments in itertools.groupby(timeline['segments'],lambda s:s['source']):
                camera=Camera(p,(w,h))
                try:
                    for s in segments:
                        lo,hi,weights,found=frame_map(s,pts[p],anchors.get(p,()))
                        used_marks.setdefault(p,set()).update(f['source_frame'] for f in found)
                        if found:s['gesture_anchors']=found
                        if written!=s['start_frame']:raise ValueError('Presenter clock discontinuity')
                        for a,b,weight in zip(lo,hi,weights):
                            left=camera.get(int(a));k=int(round(256*weight))
                            if a!=b and k:
                                right=camera.get(int(b))
                                image=right if k==256 else ((left.astype(np.uint16)*(256-k)+right.astype(np.uint16)*k+128)>>8).astype(np.uint8)
                            else:image=left
                            encoder.stdin.write(image);written+=1
                finally:camera.close()
        finally:encoder.stdin.close()
        if encoder.wait():raise RuntimeError('Failed to encode presenter master')
    if any(marks-used_marks.get(p,set()) for p,marks in anchors.items()):raise ValueError('Gesture outside all retained speech spans')
    info=probe(out)
    if (written!=timeline['total_frames'] or info['avg_frame_rate']!='30/1' or int(info['nb_frames'])!=written):
        raise ValueError('Host frame count differs from narration clock')
    timeline['host_geometry']={'width':w,'height':h,'layout':'fit_center'}


@contextmanager
def publish_lock(directory):
    # OS lock, automatically released on process exit; unrelated job outputs may coexist.
    lock=(directory/'.host-breath.lock').open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            if lock.seek(0,2)==0:lock.write(b'0');lock.flush()
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:lock.close()


def build(config_path,output_dir,speed=1.0):
    if not math.isfinite(speed) or speed<=0:raise ValueError('speed must be positive and finite')
    config_path=Path(config_path).resolve(strict=True)
    config,rows,anchors=load_config(config_path)
    out=Path(output_dir).resolve();out.mkdir(parents=True,exist_ok=True)
    sources=list(dict.fromkeys(r['source'] for r in rows))
    protected={Path(p) for p in sources}|{config_path}
    deliverables=['narration.wav','original-host.mp4','speech_knots.json','timeline.json']
    if any((out/name).resolve() in protected for name in deliverables):
        raise ValueError('Input recording/config would be overwritten. Use a separate output directory.')
    def state(path):
        st=Path(path).stat()
        return st.st_size,st.st_mtime_ns
    with publish_lock(out):
        stage=out/('.host-breath-'+uuid.uuid4().hex);stage.mkdir()
        try:
            inputs={p:state(p) for p in protected}
            raw={p:read_pcm(p) for p in sources}
            timeline=render_audio(rows,raw,speed,stage);del raw
            movie=stage/'original-host.mp4';render_host(config,timeline,anchors,movie)
            knots=[dict(sentence=w['sentence'],source=w['source'],edge=edge,source_sec=w['raw_'+edge+'_sec'],
                        output_frame=w[edge+'_sec']*FPS) for w in timeline['sentence_windows'] for edge in ('start','end')]
            timeline.update(speech_knots=knots,config_sha256=digest(config_path),host_file=movie.name,
                            narration_file='narration.wav',host_sha256=digest(movie),
                            narration_sha256=digest(stage/'narration.wav'),
                            source_sha256={p:digest(p) for p in sources})
            if any(state(p)!=metadata for p,metadata in inputs.items()):
                raise ValueError('Source recording or configuration changed during conform. Retry with stable inputs.')
            save(stage/'speech_knots.json',knots);save(stage/'timeline.json',timeline)
            # Save old inodes before publishing any output. Windows can deny a
            # rename while an encoder or video player has a later file open.
            backups={}
            for name in deliverables:
                old=out/name
                if old.exists():
                    backup=stage/(name+'.previous')
                    try:os.link(old,backup)
                    except OSError:shutil.copy2(old,backup)
                    backups[name]=backup
            replaced=[]
            try:
                # Readers verify the timeline's hashes; publish that record last.
                for name in deliverables:
                    os.replace(stage/name,out/name)
                    replaced.append(name)
            except BaseException:
                for name in reversed(replaced):
                    if name in backups:os.replace(backups[name],out/name)
                    else:(out/name).unlink()
                raise
        finally:shutil.rmtree(stage)
    return timeline


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('--config',type=Path,required=True);cli.add_argument('--output-dir',type=Path,required=True)
    cli.add_argument('--speed',type=float,default=1.0)
    args=cli.parse_args()
    try:
        result=build(args.config,args.output_dir,args.speed)
    except (ValueError,KeyError,IndexError,TypeError,OSError,subprocess.CalledProcessError) as error:
        cli.exit(1,f'host_breath_cut: {error}\n')
    print(json.dumps({'status':'PASS','frames':result['total_frames'],'speed':result['speed'],
                      'wsola_calls':result['wsola_calls'],'gaps':len(result['actual_gaps'])}))

