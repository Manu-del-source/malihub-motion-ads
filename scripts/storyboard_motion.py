#!/usr/bin/env python3
"""Render an agent-authored layered storyboard, not a preset advertisement."""
import argparse
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from finish_ad import finish

SIZES = {"9:16": (1080, 1920), "4:5": (1080, 1350),
         "1:1": (1080, 1080), "16:9": (1920, 1080)}
FPS = 30
EASE = {
    "linear": lambda t: t,
    "smooth": lambda t: t*t*(3-2*t),
    "out": lambda t: 1-(1-t)**3,
    "in": lambda t: t**3,
    "back": lambda t: 1+2.70158*(t-1)**3+1.70158*(t-1)**2,
}
DEFAULTS = {"x": .5, "y": .5, "scale": 1, "rotation": 0, "opacity": 1}


FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
WEIGHT_FONTS = {"display-light": "Light", "display": "Regular",
                "display-medium": "Medium", "display-bold": "Bold"}


def font(spec, size, root):
    aliases = {"sans": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf",
               "serif": "DejaVuSerif.ttf", "mono": "DejaVuSansMono.ttf"}
    if spec in WEIGHT_FONTS:
        path = FONT_DIR / "SpaceGrotesk.ttf"
        if not path.exists():
            raise ValueError("Bundled display font missing: fonts/SpaceGrotesk.ttf")
        f = ImageFont.truetype(str(path), size)
        f.set_variation_by_name(WEIGHT_FONTS[spec])
        return f
    if spec in aliases:
        return ImageFont.truetype(aliases[spec], size)
    return ImageFont.truetype(str(root / spec), size)


def sprite(layer, size, root):
    w, h = size
    kind = layer["type"]
    if kind == "text":
        f = font(layer.get("font", "bold"), max(1, round(layer["size"]*w)), root)
        value = layer["text"]
        align = layer.get("align", "center")
        if align not in ("left", "center", "right"):
            raise ValueError("Invalid text alignment")
        spacing = round(layer.get("spacing", .012)*w)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        box = d.multiline_textbbox((0, 0), value, font=f, spacing=spacing, align=align)
        im = Image.new("RGBA", (max(1,math.ceil(box[2]-box[0]+4)), max(1,math.ceil(box[3]-box[1]+4))))
        ImageDraw.Draw(im).multiline_text((2-box[0],2-box[1]), value, font=f,
            fill=layer["color"], spacing=spacing, align=align)
        if im.width > w*layer.get("max_width", .92):
            raise ValueError(f"Text too wide; resize or add line breaks: {value!r}")
        return im
    sw, sh = max(1, round(layer["width"]*w)), max(1, round(layer["height"]*h))
    if kind == "image":
        with Image.open(root / layer["src"]) as source:
            im = ImageOps.exif_transpose(source).convert("RGBA")
        mode = layer.get("fit", "cover")
        if mode == "cover":
            im = ImageOps.fit(im, (sw,sh), Image.Resampling.LANCZOS)
        elif mode == "contain":
            im = ImageOps.contain(im, (sw,sh), Image.Resampling.LANCZOS)
            sw,sh = im.size
        else:
            raise ValueError("fit must be cover or contain")
        radius = round(layer.get("radius", 0)*w)
        if radius:
            mask = Image.new("L", im.size)
            ImageDraw.Draw(mask).rounded_rectangle((0,0,sw-1,sh-1),radius,fill=255)
            from PIL import ImageChops
            im.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
        return im
    im = Image.new("RGBA", (sw,sh))
    d = ImageDraw.Draw(im)
    box = (0,0,sw-1,sh-1)
    style = dict(fill=layer.get("color"), outline=layer.get("stroke"),
                 width=max(1,round(layer.get("stroke_width", .002)*w)))
    if kind == "rect":
        d.rounded_rectangle(box, round(layer.get("radius",0)*w), **style)
    elif kind == "ellipse":
        d.ellipse(box, **style)
    else:
        raise ValueError(f"Unknown layer type: {kind}")
    return im


def tracks(layer, duration):
    result = {}
    for key, default in DEFAULTS.items():
        raw = layer.get("keyframes", {}).get(key, [])
        points = [(0, float(layer.get(key, default)), "linear")]
        for item in raw:
            time, value = map(float, item[:2])
            ease = item[2] if len(item) == 3 else "smooth"
            if not math.isfinite(time) or not math.isfinite(value) or not 0 <= time <= duration or ease not in EASE:
                raise ValueError(f"Invalid {key} keyframe")
            if (key == "scale" and not 0 < value <= 8) or (key == "opacity" and not 0 <= value <= 1):
                raise ValueError(f"Invalid {key} keyframe value")
            if time == 0 and len(points) == 1:
                points[0] = (time,value,ease)
            elif time <= points[-1][0]:
                raise ValueError("Keyframes must be strictly increasing")
            else:
                points.append((time,value,ease))
        if not math.isfinite(points[0][1]) or (key == "scale" and not 0 < points[0][1] <= 8) or (key == "opacity" and not 0 <= points[0][1] <= 1):
            raise ValueError(f"Invalid initial {key}")
        result[key] = points
    unknown = set(layer.get("keyframes", {})) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"Unknown animated properties: {unknown}")
    return result


def at(points, t):
    for a,b in zip(points,points[1:]):
        if t < b[0]:
            u = EASE[b[2]]((t-a[0])/(b[0]-a[0]))
            return a[1]+(b[1]-a[1])*u
    return points[-1][1]


def compile_job(job, root):
    size = SIZES[job.get("format","9:16")]
    scenes, events = [], []
    offset = 0
    for scene in job["scenes"]:
        duration = float(scene["duration"])
        if not math.isfinite(duration) or not .2 <= duration <= 180:
            raise ValueError("Scene duration must be .2–180 seconds")
        frames = round(duration*FPS)
        layers = []
        for layer in scene["layers"]:
            start, end = float(layer.get("start",0)), float(layer.get("end",duration))
            if not 0 <= start < end <= duration:
                raise ValueError("Layer timing is out of scene bounds")
            layers.append((sprite(layer,size,root), tracks(layer,duration), start,end))
        transition = scene.get("transition", "cut")
        transition_frames = round(float(scene.get("transition_duration",.25))*FPS) if transition != "cut" else 0
        if transition not in ("cut","dissolve","wipe-left","wipe-up") or not 0 <= transition_frames < frames:
            raise ValueError("Invalid transition")
        if offset == 0 and transition != "cut":
            raise ValueError("First scene must use a cut")
        scenes.append((scene["background"],frames,layers,transition,transition_frames))
        for cue in scene.get("cues",[]):
            frame = round(float(cue["time"])*FPS)
            if not 0 <= frame < frames:
                raise ValueError("Sound cue must be inside the scene")
            events.append(dict({k:v for k,v in cue.items() if k != "time"},frame=offset+frame))
        offset += frames
    if not scenes or offset > 180*FPS:
        raise ValueError("Storyboard must have 1 or more scenes and be at most 180 seconds")
    return size,scenes,sorted(events,key=lambda e:e["frame"])


def frame(bg, layers, t, size):
    canvas = Image.new("RGBA",size,bg)
    for original, anim, start, end in layers:
        if not start <= t < end:
            continue
        p = {k:at(v,t) for k,v in anim.items()}
        opacity = max(0,min(1,p["opacity"]))
        if opacity <= 0:
            continue
        scale = max(.001,min(8,p["scale"]))
        im = original
        if abs(scale-1)>.001:
            im = im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.BICUBIC)
        if p["rotation"]:
            im = im.rotate(-p["rotation"],resample=Image.Resampling.BICUBIC,expand=True)
        if opacity < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda x:round(x*opacity)))
        canvas.alpha_composite(im,(round(p["x"]*size[0]-im.width/2),round(p["y"]*size[1]-im.height/2)))
    return canvas.convert("RGB")


def render(job, root, out):
    size,scenes,events = compile_job(job,root)
    out.mkdir(parents=True,exist_ok=True)
    visuals = out/"visuals.mp4"
    args = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
            "-pix_fmt","rgb24","-s",f"{size[0]}x{size[1]}","-r",str(FPS),"-i","-",
            "-an","-c:v","libx264","-threads","4","-preset","fast","-crf","17",
            "-pix_fmt","yuv420p",str(visuals)]
    previous = None
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        try:
            for bg,n,layers,transition,tn in scenes:
                for i in range(n):
                    image = frame(bg,layers,i/FPS,size)
                    if previous is not None and i<tn:
                        u = (i+1)/tn
                        if transition=="dissolve":
                            image = Image.blend(previous,image,u)
                        else:
                            old = previous.copy()
                            x,y = size
                            region = (round(x*(1-u)),0,x,y) if transition=="wipe-left" else (0,round(y*(1-u)),x,y)
                            old.paste(image.crop(region),region[:2])
                            image = old
                    proc.stdin.write(image.tobytes())
                previous = image
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg encoding failed")
    audio = dict(job.get("audio",{}))
    for key in ("music","voice"):
        if key in audio:
            audio[key] = str((root/audio[key]).resolve())
    audio.update(video=str(visuals),format=job.get("format","9:16"),events=events)
    # No inherited musical style: explicitly choose one or master silently.
    audio.setdefault("preset","silent")
    (out/"finish_job.json").write_text(json.dumps(audio,indent=2))
    return finish(audio,out/"master")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",type=Path)
    p.add_argument("--out-dir",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(render(json.loads(a.job.read_text()),a.job.resolve().parent,a.out_dir),indent=2))
