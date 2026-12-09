#!/usr/bin/env python3
"""Voice-first clip conform: use a verified, complete narration as the master clock."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path

def run(args):
    subprocess.run(args, check=True)

def probe(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],text=True))

def gaps(path):
    p=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-af","silencedetect=n=-38dB:d=0.18","-f","null","-"],capture_output=True,text=True,check=True)
    starts=re.findall(r"silence_start: ([\d.]+)",p.stderr)
    ends=re.findall(r"silence_end: ([\d.]+)",p.stderr)
    return [{"start":float(a),"end":float(b)} for a,b in zip(starts,ends)]

def stamp(t):
    h,r=divmod(round(t*1000),3600000);m,r=divmod(r,60000);s,ms=divmod(r,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def render(job,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    voice=Path(job["voice"]);vd=probe(voice)
    lead=float(job.get("lead",.15));tail=float(job.get("tail",1.2))
    if not all(math.isfinite(x) and 0<=x<=5 for x in (lead,tail)) or not 0<vd<=180:
        raise ValueError("Invalid narration length or padding")
    total=round((lead+vd+tail)*30)/30
    if total<lead+vd:total+=1/30
    total=round(total,6)
    scenes=job["scenes"]
    if not scenes or len(scenes)>30:raise ValueError("Provide 1–30 scenes")
    # Marks refer to the unmodified narration, first scene begins at video zero.
    marks=[float(x["at"]) for x in scenes]
    if marks[0]!=0 or any(not math.isfinite(x) or x<0 or x>=vd for x in marks) or any(b<=a for a,b in zip(marks,marks[1:])):
        raise ValueError("Scene marks must rise from 0 and lie inside narration")
    bounds=[0]+[round((lead+x)*30)/30 for x in marks[1:]]+[total]
    if job.get("transcript_verified") is not True:
        raise ValueError("Listen to narration and confirm its text and marks first")
    width,height=job.get("size",[720,1280])
    if not isinstance(width,int) or not isinstance(height,int) or min(width,height)<180 or max(width,height)>2160 or width%2 or height%2:raise ValueError("Invalid dimensions")
    args=["ffmpeg","-v","error","-y","-i",str(voice)]
    filters=[];captions=[]
    for i,scene in enumerate(scenes):
        path=Path(scene["clip"]);a=float(scene["in"]);b=float(scene["out"]);d=bounds[i+1]-bounds[i]
        if not all(map(math.isfinite,(a,b,d))) or not 0<=a<b<=probe(path)+.03 or d<.3:raise ValueError(f"Invalid scene {i+1}")
        speed=(b-a)/d
        if not .5<=speed<=2:raise ValueError(f"Scene {i+1} speed outside 0.5–2x; choose another source range")
        args+=["-i",str(path)]
        filters.append(f"[{i+1}:v]trim=start={a}:end={b},setpts={1/speed}*(PTS-STARTPTS),scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.2,trim=duration={d},setpts=PTS-STARTPTS[v{i}]")
        text=str(scene["text"]).strip()
        if not text:raise ValueError("Provide verified phrase text")
        end=float(scene.get("end", marks[i+1] if i+1<len(marks) else vd))
        if not marks[i]<end<=(marks[i+1] if i+1<len(marks) else vd)+.001:raise ValueError("Invalid caption end")
        captions.append(f"{i+1}\n{stamp(lead+marks[i])} --> {stamp(lead+end)}\n{text}\n")
    filters.append("".join(f"[v{i}]" for i in range(len(scenes)))+f"concat=n={len(scenes)}:v=1:a=0[v]")
    filters.append(f"[0:a]highpass=f=75,acompressor=threshold=0.06:ratio=2.5:attack=10:release=120:makeup=1.7,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,adelay={round(lead*1000)}:all=1,apad=whole_dur={total},atrim=duration={total},aformat=channel_layouts=stereo[voice]")
    if job.get("music"):
        args+=["-stream_loop","-1","-i",str(job["music"])]
        filters += ["[voice]asplit=2[vo][key]",f"[{len(scenes)+1}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={total},volume=0.25,afade=t=out:st={max(0,total-.7)}:d=0.7[bed]","[bed][key]sidechaincompress=threshold=0.025:ratio=5:attack=15:release=250[duck]","[duck][vo]amix=inputs=2:normalize=0,alimiter=limit=0.89:level=0[a]"]
    else:filters.append("[voice]alimiter=limit=0.89:level=0[a]")
    run(args+["-filter_complex",";".join(filters),"-map","[v]","-map","[a]","-c:v","libx264","-preset","fast","-crf","18","-c:a","aac","-b:a","192k","-t",str(total),"-movflags","+faststart",str(out/"video.mp4")])
    (out/"captions.srt").write_text("\n".join(captions),encoding="utf-8")
    (out/"timing.json").write_text(json.dumps({"voice_duration":vd,"duration":total,"scene_boundaries":bounds,"detected_pauses":gaps(voice)},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("job",nargs="?",type=Path);p.add_argument("--out-dir",type=Path);p.add_argument("--inspect",type=Path)
    a=p.parse_args()
    if a.inspect:print(json.dumps({"duration":probe(a.inspect),"candidate_pauses":gaps(a.inspect)},indent=2))
    elif a.job and a.out_dir:render(json.loads(a.job.read_text()),a.out_dir)
    else:p.error("Provide --inspect or job and --out-dir")
