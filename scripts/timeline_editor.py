#!/usr/bin/env python3
"""Standalone footage timeline editor. Uses local assets, FFmpeg and ffprobe."""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

FORMATS={"9:16":(1080,1920),"4:5":(1080,1350),"1:1":(1080,1080),"16:9":(1920,1080)}
TRANSITIONS={"cut","fade","wipeleft","slideright","smoothleft","zoomin","fadeblack","circleopen","circleclose","radial","hblur","diagtl","squeezev"}
GRADES={"neutral":(1,0,1),"warm":(1.07,.015,1.08),"muted":(1.04,0,.75),"vivid":(1.10,0,1.15)}

def run(*args):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-filter_complex_threads","1",*map(str,args)],check=True)

def probe(path):
    r=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],text=True)
    return float(r.strip())

def number(value,low,high,label):
    n=float(value)
    if not math.isfinite(n) or not low <= n <= high:
        raise ValueError(f"Invalid {label}: {value}")
    return n

def plan(job):
    clips=job["clips"]
    if not 1<=len(clips)<=30: raise ValueError("Supply 1 to 30 clips")
    result=[]
    total=0
    for i,c in enumerate(clips):
        source=Path(c["path"])
        if not source.is_file(): raise ValueError(f"Missing clip: {source}")
        length=probe(source)
        start=number(c.get("in",0),0,length,"in")
        end=number(c.get("out",length),start,length,"out")
        speed=number(c.get("speed",1),.25,4,"speed")
        frames=round((end-start)/speed*30)
        if frames<9: raise ValueError("Each segment must last at least 0.3 seconds")
        transition=c.get("transition","cut") if i else "cut"
        if transition not in TRANSITIONS: raise ValueError("Unknown transition")
        overlap=0 if transition=="cut" else round(number(c.get("fade",.3),.1,2,"fade")*30)
        if overlap and (overlap>=frames or overlap>=result[-1]["frames"]): raise ValueError("Transition exceeds clip duration")
        grade=c.get("grade","neutral")
        if grade not in GRADES: raise ValueError("Unknown grade")
        fit=c.get("fit","contain")
        if fit not in ("contain","cover"): raise ValueError("Unknown fit")
        total+=frames-overlap
        result.append(dict(path=str(source),start=start,end=end,speed=speed,frames=frames,transition=transition,overlap=overlap,grade=grade,fit=fit))
    if total>180*30: raise ValueError("Timeline exceeds 180 seconds")
    return result,total

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("job",type=Path)
    ap.add_argument("--out-dir",type=Path,required=True)
    ap.add_argument("--preview",action="store_true")
    ap.add_argument("--plan-only",action="store_true")
    a=ap.parse_args()
    job=json.loads(a.job.read_text())
    w,h=FORMATS[job.get("format","9:16")]
    if a.preview: w,h=w//2//2*2,h//2//2*2
    clips,total=plan(job)
    music=job.get("music")
    if music and not Path(music).is_file(): raise ValueError("Missing licensed music")
    gain=number(job.get("music_gain",.3),0,1,"music gain")
    report={"clips":clips,"duration":total/30,"width":w,"height":h,"fps":30,"source_audio":"muted","music":bool(music)}
    if a.plan_only:
        print(json.dumps(report,indent=2)); return
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        rendered=[]
        for i,c in enumerate(clips):
            out=root/f"clip{i}.mp4"
            contrast,brightness,sat=GRADES[c["grade"]]
            if c["fit"]=="cover":
                resize=f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
            else:
                resize=f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
            vf=f"setpts=(PTS-STARTPTS)/{c['speed']},fps=30,{resize},setsar=1,eq=contrast={contrast}:brightness={brightness}:saturation={sat},format=yuv420p,tpad=stop_mode=clone:stop_duration=1"
            run("-ss",c["start"],"-t",c["end"]-c["start"],"-i",c["path"],"-an","-vf",vf,"-frames:v",c["frames"],"-c:v","libx264","-preset","fast",out)
            rendered.append(out)
        current=rendered[0]
        elapsed=clips[0]["frames"]
        for i,c in enumerate(clips[1:],1):
            out=root/f"join{i}.mp4"
            fade=c["overlap"]/30
            if fade:
                graph=f"[0:v][1:v]xfade=transition={c['transition']}:duration={fade}:offset={(elapsed-c['overlap'])/30},format=yuv420p[v]"
            else:
                graph="[0:v][1:v]concat=n=2:v=1:a=0[v]"
            elapsed+=c["frames"]-c["overlap"]
            run("-i",current,"-i",rendered[i],"-filter_complex",graph,"-map","[v]","-frames:v",elapsed,"-c:v","libx264","-preset","fast",out)
            current=out
        duration=total/30
        sound=["-stream_loop","-1","-i",music] if music else ["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
        out=a.out_dir/"video.mp4"
        fade=min(1.5,duration/2)
        run("-i",current,*sound,"-map","0:v","-map","1:a","-af",f"volume={gain},afade=t=out:st={duration-fade}:d={fade}","-c:v","copy","-c:a","aac","-t",duration,"-movflags","+faststart",out)
        run("-ss",duration*.4,"-i",out,"-frames:v",1,a.out_dir/"cover.jpg")
        run("-i",out,"-vf",f"fps=12/{duration},scale=270:-2,tile=4x3","-frames:v",1,a.out_dir/"contact_sheet.jpg")
    report["actual_duration"]=probe(out)
    (a.out_dir/"edit_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
