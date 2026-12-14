#!/usr/bin/env python3
"""Master a rendered visual edit with a frame-aligned sound cue sheet."""
import argparse
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

from audio_studio import export, EFFECTS, PRESETS


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    *map(str, args)], check=True)


def probe(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)], text=True))


def video_info(path):
    stream = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    fps = Fraction(stream["avg_frame_rate"])
    if fps <= 0:
        raise ValueError("Video must have a valid frame rate")
    duration = float(stream["duration"])
    if not math.isfinite(duration) or not 0 < duration <= 180:
        raise ValueError("Video duration must be between 0 and 180 seconds")
    return stream, fps, duration


def cue_plan(job, fps, duration):
    cues = []
    events = job.get("events", [])
    previous = -1
    for event in events:
        frame = event["frame"]
        if type(frame) is not int or frame < previous or not 0 <= frame / fps < duration:
            raise ValueError("Events require ordered, in-range integer frame numbers")
        previous = frame
        time = float(frame / fps)
        effect = event.get("effect")
        if effect is None:
            continue
        if effect not in EFFECTS:
            raise ValueError("Unknown sound effect")
        lead = float(event.get("lead", 0))
        gain = float(event.get("gain", .2))
        if not math.isfinite(lead) or not 0 <= lead <= 1:
            raise ValueError("Lead must be 0 to 1 seconds")
        if not math.isfinite(gain) or not 0 <= gain <= 1:
            raise ValueError("Gain must be 0 to 1")
        cues.append({"time": max(0, time-lead), "effect": effect, "gain": gain})
    return cues


def finish(job, out):
    src = Path(job["video"])
    out.mkdir(parents=True, exist_ok=True)
    target = out / "video.mp4"
    if src.resolve() == target.resolve():
        raise ValueError("Use a different output directory from the source")
    stream, fps, duration = video_info(src)
    expected = job.get("format", "9:16")
    dimensions = {"9:16": (1080, 1920), "4:5": (1080, 1350),
                  "1:1": (1080, 1080), "16:9": (1920, 1080)}
    w, h = dimensions[expected]
    if (stream["width"], stream["height"]) != (w,h) or fps != 30:
        raise ValueError(f"Source must be {w}x{h} at 30 fps; normalize or re-render first")
    cues = cue_plan(job, fps, duration)
    preset = job.get("preset", "cinematic")
    if preset not in PRESETS:
        raise ValueError("Unknown music preset")
    audio = {"duration":duration,"preset":preset,"cues":cues}
    for key in ("music","voice","seed","bpm"):
        if key in job:
            audio[key] = job[key]
    if audio.get("voice"):
        voice_info = probe(audio["voice"])
        voice_duration = float(voice_info["format"]["duration"])
        if voice_duration > duration:
            raise ValueError("Narration exceeds visual edit; conform the visual timeline first")
    mix = out / "mix.wav"
    meta = export(audio, mix)
    ffmpeg("-i",src,"-i",mix,"-map","0:v:0","-map","1:a:0",
           "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
           "-c:a","aac","-b:a","192k","-t",duration,"-movflags","+faststart",target)
    ffmpeg("-i",target,"-f","null","-")
    result = probe(target)
    final, final_fps, final_duration = video_info(target)
    audio_stream = next(s for s in result["streams"] if s["codec_type"] == "audio")
    if (final["width"],final["height"],final_fps,final["codec_name"],audio_stream["codec_name"]) != (w,h,30,"h264","aac"):
        raise ValueError("Export format failed verification")
    if abs(final_duration-duration)>1/float(fps):
        raise ValueError("Export duration drift exceeds one frame")
    ffmpeg("-ss",duration*.4,"-i",target,"-frames:v",1,out/"cover.jpg")
    ffmpeg("-i",target,"-vf",f"fps=12/{duration},scale=270:-2,tile=4x3",
           "-frames:v",1,out/"contact_sheet.jpg")
    report = {"technical_pass":True,"visual_review_required":True,
              "audio_review_required":True,"format":expected,"duration":final_duration,
              "fps":float(final_fps),"events":job.get("events",[]),"audio":meta,
              "source_audio":"replaced with new mix"}
    (out/"finish_report.json").write_text(json.dumps(report,indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("job",type=Path)
    p.add_argument("--out-dir",type=Path,required=True)
    args = p.parse_args()
    print(json.dumps(finish(json.loads(args.job.read_text()),args.out_dir),indent=2))

