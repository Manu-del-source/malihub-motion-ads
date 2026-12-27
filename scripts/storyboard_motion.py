#!/usr/bin/env python3
"""Render an agent-authored layered storyboard, not a preset advertisement."""
import argparse
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageChops, ImageColor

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
DEFAULTS = {"x": .5, "y": .5, "scale": 1, "rotation": 0, "opacity": 1, "scale_x": 1, "scale_y": 1, "reveal": 1}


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
            if (key in ("scale", "scale_x", "scale_y") and not 0 < value <= 8) or (key in ("opacity", "reveal") and not 0 <= value <= 1):
                raise ValueError(f"Invalid {key} keyframe value")
            if time == 0 and len(points) == 1:
                points[0] = (time,value,ease)
            elif time <= points[-1][0]:
                raise ValueError("Keyframes must be strictly increasing")
            else:
                points.append((time,value,ease))
        if not math.isfinite(points[0][1]) or (key in ("scale", "scale_x", "scale_y") and not 0 < points[0][1] <= 8) or (key in ("opacity", "reveal") and not 0 <= points[0][1] <= 1):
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


def compile_layers(items, size, root, duration):
    layers = []
    for layer in items:
        start, end = float(layer.get("start", 0)), float(layer.get("end", duration))
        if not 0 <= start < end <= duration:
            raise ValueError("Layer timing is out of bounds")
        anim = tracks(layer, duration)
        path = layer.get("path", [])
        if path:
            if not isinstance(path, list) or set(layer.get("keyframes", {})) & {"x", "y"}:
                raise ValueError("Path must be an array and cannot mix with x/y keyframes")
            cursor = 0
            for segment in path:
                finish_time = float(segment["end"])
                points = segment["points"]
                if not cursor < finish_time <= duration or len(points) != 4:
                    raise ValueError("Each path segment needs four cubic Bezier points and increasing end time")
                if any(len(pt) != 2 or not all(math.isfinite(float(v)) for v in pt) for pt in points):
                    raise ValueError("Path coordinates must be finite pairs")
                if segment.get("ease", "smooth") not in EASE:
                    raise ValueError("Unknown path easing")
                cursor = finish_time
            for a,b in zip(path,path[1:]):
                if a["points"][-1] != b["points"][0]:
                    raise ValueError("Consecutive path segments must share endpoints")
            anim["_path"] = path
        reveal_mode = layer.get("reveal_mode", "left")
        if reveal_mode not in ("left", "right", "up", "down", "radial"):
            raise ValueError("Unknown reveal mode")
        anim["_reveal_mode"] = reveal_mode
        if layer.get("glow"):
            glow = layer["glow"]
            radius = float(glow["radius"])
            strength = float(glow.get("strength", .7))
            if not math.isfinite(radius) or not 0 < radius <= .15 or not 0 <= strength <= 1:
                raise ValueError("Invalid glow radius or strength")
            anim["_glow"] = (ImageColor.getrgb(glow["color"])[:3], radius*size[0], strength)
        layers.append((sprite(layer,size,root), anim, start,end))
    return layers


def path_at(path, t):
    start = 0
    for segment in path:
        end = float(segment["end"])
        if t <= end:
            u = max(0,min(1,(t-start)/(end-start)))
            u = EASE[segment.get("ease","smooth")](u)
            q = 1-u
            weights = (q**3,3*q*q*u,3*q*u*u,u**3)
            return tuple(sum(float(p[k])*w for p,w in zip(segment["points"],weights)) for k in (0,1))
        start = end
    return tuple(map(float,path[-1]["points"][-1]))


def reveal_image(im, amount, mode):
    amount = max(0,min(1,amount))
    if amount >= 1:
        return im
    w,h = im.size
    mask = Image.new("L", im.size)
    d = ImageDraw.Draw(mask)
    if amount:
        if mode == "radial":
            radius = math.hypot(w,h)*amount/2
            d.ellipse((w/2-radius,h/2-radius,w/2+radius,h/2+radius),fill=255)
        else:
            box = {"left":(0,0,round(w*amount)-1,h-1),
                   "right":(w-round(w*amount),0,w-1,h-1),
                   "up":(0,h-round(h*amount),w-1,h-1),
                   "down":(0,0,w-1,round(h*amount)-1)}[mode]
            if box[2] >= box[0] and box[3] >= box[1]:
                d.rectangle(box,fill=255)
    im = im.copy()
    im.putalpha(ImageChops.multiply(im.getchannel("A"),mask))
    return im


def compile_job(job, root):
    size = SIZES[job.get("format","9:16")]
    scenes, events = [], []
    offset = 0
    for scene in job["scenes"]:
        duration = float(scene["duration"])
        if not math.isfinite(duration) or not .2 <= duration <= 180:
            raise ValueError("Scene duration must be .2–180 seconds")
        frames = round(duration*FPS)
        layers = compile_layers(scene["layers"],size,root,duration)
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


def composite_layers(canvas, layers, t, size):
    for original, anim, start, end in layers:
        if not start <= t < end:
            continue
        p = {k:at(anim[k],t) for k in DEFAULTS}
        if "_path" in anim:
            p["x"],p["y"] = path_at(anim["_path"],t)
        opacity = max(0,min(1,p["opacity"]))
        if opacity <= 0:
            continue
        scale = max(.001,min(8,p["scale"]))
        im = original
        sx = max(.001,min(8,scale*p["scale_x"]))
        sy = max(.001,min(8,scale*p["scale_y"]))
        if abs(sx-1)>.001 or abs(sy-1)>.001:
            im = im.resize((max(1,round(im.width*sx)),max(1,round(im.height*sy))),Image.Resampling.BICUBIC)
        im = reveal_image(im,p["reveal"],anim["_reveal_mode"])
        if p["rotation"]:
            im = im.rotate(-p["rotation"],resample=Image.Resampling.BICUBIC,expand=True)
        if opacity < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda x:round(x*opacity)))
        x,y = round(p["x"]*size[0]-im.width/2),round(p["y"]*size[1]-im.height/2)
        if "_glow" in anim:
            color,radius,strength = anim["_glow"]
            pad = math.ceil(radius*3)
            alpha = Image.new("L",(im.width+2*pad,im.height+2*pad))
            alpha.paste(im.getchannel("A"),(pad,pad))
            alpha = alpha.filter(ImageFilter.GaussianBlur(radius)).point(lambda a: round(a*strength))
            halo = Image.new("RGBA",alpha.size,color+(0,))
            halo.putalpha(alpha)
            canvas.alpha_composite(halo,(x-pad,y-pad))
        canvas.alpha_composite(im,(x,y))
    return canvas


def frame(bg, layers, t, size):
    return composite_layers(Image.new("RGBA",size,bg),layers,t,size).convert("RGB")


def motion_frame(bg,layers,t,size,global_layers,global_time,samples=1,shutter=.5,scene_duration=None,total_duration=None):
    # Sample a centered shutter interval, without mixing frames across a hard cut.
    # Full-frame accumulation uses equal weights, including the persistent overlay.
    import numpy as np
    accum = None
    for i in range(samples):
        delta = 0 if samples == 1 else ((i+.5)/samples-.5)*shutter/FPS
        local = max(0,t+delta)
        if scene_duration is not None:
            local = min(local,math.nextafter(scene_duration,0))
        absolute = max(0,global_time+delta)
        if total_duration is not None:
            absolute = min(absolute,math.nextafter(total_duration,0))
        canvas = composite_layers(Image.new("RGBA",size,bg),layers,local,size)
        image = composite_layers(canvas,global_layers,absolute,size).convert("RGB")
        if samples == 1:
            return image
        a = np.asarray(image,dtype=np.uint16)
        accum = a if accum is None else accum+a
    return Image.fromarray(((accum+samples//2)//samples).astype(np.uint8),"RGB")


def render(job, root, out, visual_only=False):
    size,scenes,events = compile_job(job,root)
    out.mkdir(parents=True,exist_ok=True)
    visuals = out/"visuals.mp4"
    args = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
            "-pix_fmt","rgb24","-s",f"{size[0]}x{size[1]}","-r",str(FPS),"-i","-",
            "-an","-c:v","libx264","-threads","4","-preset","fast","-crf","17",
            "-pix_fmt","yuv420p",str(visuals)]
    total = sum(scene[1] for scene in scenes)/FPS
    global_layers = compile_layers(job.get("global_layers",[]),size,root,total)
    samples = job.get("motion_blur_samples",1)
    shutter = float(job.get("shutter",.5))
    if type(samples) is not int or not 1 <= samples <= 9 or not 0 <= shutter <= 1:
        raise ValueError("Motion blur samples must be 1–9 and shutter 0–1")
    previous = None
    offset = 0
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        try:
            for bg,n,layers,transition,tn in scenes:
                for i in range(n):
                    # Blur the scene itself. Overlay layers are evaluated on the entire timeline,
                    # never reset or held by an incoming scene transition.
                    image = motion_frame(bg,layers,i/FPS,size,[],(offset+i)/FPS,samples,shutter,n/FPS,total)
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
                    if i == n-1:
                        previous_scene = image
                    if global_layers:
                        # Composite the persistent layer after the transition. For blur, sample its
                        # motion over the same stationary incoming composition.
                        if samples == 1:
                            image = composite_layers(image.convert("RGBA"),global_layers,(offset+i)/FPS,size).convert("RGB")
                        else:
                            import numpy as np
                            acc = None
                            for j in range(samples):
                                t = max(0,min(math.nextafter(total,0),(offset+i+((j+.5)/samples-.5)*shutter)/FPS))
                                v = np.asarray(composite_layers(image.convert("RGBA"),global_layers,t,size).convert("RGB"),dtype=np.uint16)
                                acc = v if acc is None else acc+v
                            image = Image.fromarray(((acc+samples//2)//samples).astype(np.uint8),"RGB")
                    proc.stdin.write(image.tobytes())
                previous = previous_scene
                offset += n
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg encoding failed")
    if visual_only:
        return {"video":str(visuals),"frames":round(total*FPS),"duration":total,"audio":False}
    from finish_ad import finish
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
    p.add_argument("--visual-only",action="store_true",help="Render silent visuals without audio mastering")
    a = p.parse_args()
    print(json.dumps(render(json.loads(a.job.read_text()),a.job.resolve().parent,a.out_dir,a.visual_only),indent=2))

