#!/usr/bin/env python3
"""Timed narration, optional offline TTS, subtitles and audio ducking for a rendered video."""
import argparse
import json
import math
import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from audio_studio import SR, decode, export

VOICES=("awb","kal","kal16","rms","slt")

def timestamp(sec):
    ms=round(sec*1000)
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def speak(text, dst, backend, voice, model, work):
    if backend=="flite":
        if voice not in VOICES:raise ValueError("Unknown Flite voice")
        (work/"line.txt").write_text(text,encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"flite=textfile=line.txt:voice={voice}","-ar",str(SR),"-ac","2",str(dst)],cwd=work,check=True)
    elif backend=="piper":
        if not model or not Path(model).is_file():raise ValueError("Provide local licensed Piper model")
        subprocess.run(["piper","--model",str(Path(model).resolve()),"--output_file",str(dst)],input=text.encode(),check=True)
    else:raise ValueError("Unknown TTS backend")

def duration_of(path):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)],text=True))

def render(job,out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    video=Path(job["video"]).resolve();duration=duration_of(video)
    if not 0<duration<=600:raise ValueError("Video duration must be 0-600 seconds")
    segments=job["segments"]
    if not segments:raise ValueError("Supply narration segments")
    backend=job.get("backend","flite");voice=job.get("voice","slt")
    timeline=np.zeros((round(duration*SR),2),dtype=float);captions=[];previous=0
    with TemporaryDirectory() as directory:
        work=Path(directory)
        for i,seg in enumerate(segments):
            start=float(seg["start"]);text=str(seg["text"]).strip()
            if not math.isfinite(start) or not previous<=start<duration or not text:raise ValueError("Invalid or overlapping narration")
            if seg.get("file"):src=Path(seg["file"]).resolve()
            else:
                src=work/f"line{i}.wav";speak(text,src,backend,voice,job.get("model"),work)
            length=duration_of(src)
            end=start+length
            if end>duration:raise ValueError(f"Line {i+1} exceeds video duration")
            data=decode(src,length);a=round(start*SR);b=min(len(timeline),a+len(data))
            timeline[a:b]=data[:b-a];previous=end
            captions.append(f"{i+1}\n{timestamp(start)} --> {timestamp(end)}\n{text}\n")
        peak=np.max(np.abs(timeline))
        if peak:timeline*=.8/peak
        with wave.open(str(out/"voice.wav"),"wb") as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((timeline*32767).astype("<i2").tobytes())
        audio=dict(job.get("audio",{}));audio.update(duration=duration,voice=str(out/"voice.wav"))
        if job.get("retain_original_audio",True):
            if audio.get("music"):raise ValueError("Choose original audio or a replacement, not both")
            original=work/"original.wav"
            subprocess.run(["ffmpeg","-y","-v","error","-i",str(video),"-vn","-ac","2","-ar",str(SR),str(original)],check=True)
            audio.update(preset="sfx-only",music=str(original))
        else:audio.setdefault("preset","cinematic")
        export(audio,out/"mix.wav")
    (out/"captions.srt").write_text("\n".join(captions),encoding="utf-8")
    # Soft subtitle track is optional during playback; standalone SRT is also delivered.
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(video),"-i",str(out/"mix.wav"),"-i",str(out/"captions.srt"),"-map","0:v:0","-map","1:a:0","-map","2:s:0","-c:v","copy","-c:a","aac","-c:s","mov_text","-metadata:s:s:0","language=eng","-movflags","+faststart",str(out/"video.mp4")],check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("job",type=Path);p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args();render(json.loads(a.job.read_text()),a.out_dir)
