#!/usr/bin/env python3
"""Original procedural music, timed SFX, and optional licensed music/voice mixing."""
import argparse
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
PRESETS = {
    "cinematic": (76, [48, 55, 60, 64], "pad"),
    "afro-groove": (106, [45, 48, 50, 52], "syncopated"),
    "house": (124, [48, 53, 55, 57], "four"),
    "lofi": (82, [50, 53, 57, 60], "soft"),
    "corporate": (112, [48, 52, 55, 59], "pluck"),
    "ambient": (64, [48, 55, 60, 67], "pad"),
    "festive": (118, [60, 64, 67, 72], "bell"),
    "sfx-only": (120, [], "none"),
    "silent": (120, [], "none"),
}
EFFECTS = ("whoosh", "hit", "click", "pop", "rise", "chime")

def hz(n):
    return 440 * 2 ** ((n - 69) / 12)

def synth(duration, preset, seed=17, cues=(), bpm=None):
    base, notes, style = PRESETS[preset]
    bpm = float(bpm or base)
    if not 40 <= bpm <= 200 or not 0 < duration <= 600:
        raise ValueError("Duration must be 0-600s and BPM 40-200")
    n = round(duration * SR)
    mix = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    def add(at, length, gen, volume=1, pan=0):
        i = round(at * SR)
        if i >= n:
            return
        size = min(round(length * SR), n-i)
        if size <= 0 or i < 0:
            return
        t = np.arange(size) / SR
        signal = gen(t) * volume
        mix[i:i+size, 0] += signal * math.sqrt((1-pan)/2)
        mix[i:i+size, 1] += signal * math.sqrt((1+pan)/2)
    def tone(t, freq, decay=4, attack=.012):
        return (np.sin(2*np.pi*freq*t)+.22*np.sin(4*np.pi*freq*t))*np.minimum(1,t/attack)*np.exp(-decay*t)
    if notes:
        for k in range(math.ceil(duration/beat)):
            at = k*beat
            root = notes[(k//4)%len(notes)]
            if style not in ("pad",):
                kick = style == "four" or k%4 in (0,2) or (style=="syncopated" and k%4==3)
                if kick:
                    add(at,.32,lambda t: np.sin(2*np.pi*(48*t+2*(1-np.exp(-35*t))))*np.exp(-15*t),.32)
                if k%4 in (1,3):
                    add(at,.18,lambda t:rng.normal(size=len(t))*np.exp(-24*t),.065, .15)
                for offset in (0,.5) if style!="syncopated" else (.25,.75):
                    add(at+beat*offset,.07,lambda t:rng.normal(size=len(t))*np.exp(-65*t),.035, -.25)
                add(at+(.5*beat if style=="syncopated" else 0),beat*.8,lambda t:tone(t,hz(root-12),5),.14)
                if style in ("bell","pluck","soft","syncopated"):
                    note=notes[(k+1)%len(notes)]+12
                    add(at+beat*.25,beat*.7,lambda t:tone(t,hz(note),7 if style=="bell" else 4),.075,.35)
            if k%4==0:
                for j,offset in enumerate((0,7,12)):
                    length=beat*4
                    add(at,length,lambda t,f=hz(root+offset),L=length:(np.sin(2*np.pi*f*t)+.35*np.sin(2*np.pi*(f+.4)*t))*np.minimum(1,t/.35)*np.minimum(1,(L-t)/.35),.06 if style=="pad" else .028,(j-1)*.55)
    for cue in cues:
        at=float(cue["time"]); kind=cue["effect"]; gain=float(cue.get("gain",.2))
        if not math.isfinite(at) or not math.isfinite(gain) or not 0<=at<duration or not 0<=gain<=1 or kind not in EFFECTS:
            raise ValueError(f"Invalid cue: {cue}")
        if kind=="whoosh" or kind=="rise":
            length=.35 if kind=="whoosh" else .75
            add(at,length,lambda t,L=length:rng.normal(size=len(t))*np.sin(np.pi*t/L)**2,gain)
        elif kind=="hit":
            add(at,.4,lambda t:np.sin(2*np.pi*(40*t+2*(1-np.exp(-35*t))))*np.exp(-12*t),gain)
        elif kind=="click":
            add(at,.06,lambda t:rng.normal(size=len(t))*np.exp(-85*t),gain)
        elif kind=="pop":
            add(at,.12,lambda t:np.sin(2*np.pi*(450*t-900*t*t))*np.exp(-30*t),gain)
        else:
            add(at,.55,lambda t:tone(t,880,7)+.5*tone(t,1320,8),gain)
    return mix, [round(k*beat,6) for k in range(math.ceil(duration/beat)) if k*beat<duration], bpm

def decode(path, duration, loop=False):
    cmd=["ffmpeg","-v","error"]
    if loop: cmd+=["-stream_loop","-1"]
    raw=subprocess.check_output(cmd+["-i",str(path),"-t",str(duration),"-vn","-f","f32le","-ac","2","-ar",str(SR),"-"])
    a=np.frombuffer(raw,dtype="<f4").reshape(-1,2)
    n=round(duration*SR)
    return np.pad(a[:n],((0,max(0,n-len(a))), (0,0))).astype(float)

def export(job, out):
    duration=float(job["duration"]); preset=job.get("preset","cinematic")
    if preset not in PRESETS: raise ValueError("Unknown preset")
    music, beats, bpm=synth(duration,preset,int(job.get("seed",17)),job.get("cues",[]),job.get("bpm"))
    external=job.get("music")
    voice=job.get("voice")
    if external:
        if preset not in ("sfx-only","silent"): raise ValueError("Choose sfx-only or silent with external music")
        music+=decode(external,duration,True)*.36
    if voice:
        v=decode(voice,duration)*.65
        # Smooth envelope, maintain a minimum ducked music level.
        envelope=np.max(np.abs(v),axis=1)
        step=round(SR*.04)
        env=np.array([np.max(envelope[i:i+step]) for i in range(0,len(v),step)])
        duck=np.interp(np.arange(len(v)),np.arange(len(env))*step,np.clip(1-env*4,.25,1))
        music=music*duck[:,None]+v
    t=np.arange(len(music))/SR
    music*=np.minimum(1,t/.025)[:,None]*np.minimum(1,(duration-t)/.5)[:,None]
    peak=np.max(np.abs(music))
    if peak: music*=min(1,.88/peak)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(out),"wb") as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((music*32767).astype("<i2").tobytes())
    meta={"preset":preset,"bpm":bpm,"duration":duration,"beats":beats if not external and preset not in ("silent","sfx-only") else [],"beat_source":"generated grid" if not external and preset not in ("silent","sfx-only") else "none","cues":job.get("cues",[]),"external_music":bool(external),"voice":bool(voice)}
    out.with_suffix(".json").write_text(json.dumps(meta,indent=2))
    return meta

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();export(json.loads(a.job.read_text()),a.out)
