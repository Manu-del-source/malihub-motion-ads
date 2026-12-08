#!/usr/bin/env python3
"""Original, full-screen MaliHub editorial/studio motion generator."""
import argparse
import json
import math
import re
import subprocess
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance

FORMATS = {"9:16": (1080,1920), "4:5": (1080,1350), "1:1": (1080,1080), "16:9": (1920,1080)}
FPS = 30
ACCENT = "#e9a066"

@lru_cache(maxsize=256)
def font(size, bold=True):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", max(8, int(size)))

def ease(t):
    return 1 - (1 - min(1, max(0, t))) ** 3

def text(draw, value, x, y, width, size, color, bold=True):
    value = str(value)
    while size > 12 and draw.textlength(value, font=font(size,bold)) > width:
        size -= 2
    draw.text((x,y), value, font=font(size,bold), fill=color, anchor="lt")

def validate(job):
    listing = job["listing"]
    if not str(listing.get("name","")).strip() or not re.fullmatch(r"KES (?:0|[1-9]\d{0,2}(?:,\d{3})*)(?:\.\d{2})?", listing.get("price","")):
        raise ValueError("Provide an exact listing name and formatted KES price")
    if not job.get("photo") or not Path(job["photo"]).is_file():
        raise ValueError("Real product photo required")
    if job.get("music") and not Path(job["music"]).is_file():
        raise ValueError("Music file is missing")
    if job.get("style","studio") not in ("studio","editorial","seasonal"):
        raise ValueError("Unknown style")
    if job.get("format","9:16") not in FORMATS:
        raise ValueError("Unknown output format")

def plate(photo, size, angle):
    # Preserve the source image, including its edges; do not hallucinate details.
    card = ImageOps.contain(photo, size, Image.Resampling.LANCZOS).convert("RGBA")
    return card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

def frame(job, photo, size, scene, t):
    w,h = size
    u = min(w,h)/1080
    style = job.get("style","studio")
    L = job["listing"]
    dark = scene in (0,2,4)
    bg = "#101116" if dark else "#f4f1eb"
    fg = "#ffffff" if dark else "#13151a"
    accent = "#c64448" if style == "seasonal" else ACCENT
    if style == "studio" and scene == 2: bg = "#382b48"
    if style == "seasonal" and dark: bg = "#173b32"
    im=Image.new("RGB",size,bg)
    d=ImageDraw.Draw(im)
    m=int(min(w,h)*.08)
    text(d,"MALIHUB / KENYA",m,m,w-2*m,28*u,fg)
    p=ease(t/.65)
    # Animated editorial rules, original visual system.
    yline=int(h*.85)
    d.line((m,yline,w-m,yline), fill=accent,width=max(1,int(2*u)))
    d.rectangle((m,yline,m+int((w-2*m)*min(1,t/3)),yline+int(5*u)),fill=accent)
    if scene == 0:
        text(d,"Find your next",m,int(h*.31+(1-p)*70*u),w-2*m,94*u,fg)
        text(d,"favourite.",m,int(h*.41+(1-p)*70*u),w-2*m,118*u,accent)
    elif style == "editorial" and scene == 2:
        facts = job.get("features") or [L.get("sub") or "Discover more"]
        index = min(len(facts)-1, int(t/1.4))
        local = ease((t % 1.4)/.35)
        yy = int(h*.39+(1-local)*50*u)
        d.line((m,int(h*.32),w-m,int(h*.32)), fill=accent,width=max(1,int(2*u)))
        text(d,f"{index+1:02}",m,int(h*.23),w-2*m,37*u,accent)
        text(d,facts[index],m,yy,w-2*m,100*u,fg)
        text(d,L["name"],m,int(h*.64),w-2*m,44*u,fg,False)
    elif scene in (1,2):
        # Slow push plus floating photograph with soft shadow; not true 3D.
        zoom = .90+.10*ease(t/2)
        ph=plate(photo,(int(w*.72*zoom),int(h*.43*zoom)), (1-p)*(-6 if scene==1 else 6))
        x=(w-ph.width)//2
        y=int(h*.22+(1-p)*80*u+math.sin(t*2)*8*u)
        shadow=Image.new("RGBA",size)
        sd=ImageDraw.Draw(shadow)
        sd.ellipse((int(w*.22),int(h*.69),int(w*.78),int(h*.73)),fill=(0,0,0,100))
        im=Image.alpha_composite(im.convert("RGBA"),shadow.filter(ImageFilter.GaussianBlur(22*u)))
        im.alpha_composite(ph,(x,y))
        im=im.convert("RGB")
        d=ImageDraw.Draw(im)
        if scene==1:
            text(d,L["name"],m,int(h*.72),w-2*m,66*u,fg)
        else:
            facts=job.get("features") or [L.get("sub") or "Explore the listing"]
            text(d,facts[min(len(facts)-1,int(t/1.4))],m,int(h*.72),w-2*m,62*u,fg)
    elif scene == 3:
        text(d,"Listed at",m,int(h*.31),w-2*m,42*u,fg,False)
        text(d,L["price"],m,int(h*.41+(1-p)*45*u),w-2*m,132*u,fg)
        if L.get("seller"): text(d,L["seller"],m,int(h*.59),w-2*m,36*u,fg,False)
    else:
        text(d,"MaliHub Kenya",m,int(h*.34+(1-p)*50*u),w-2*m,95*u,fg)
        text(d,"Explore the marketplace",m,int(h*.49),w-2*m,48*u,accent)
        text(d,"malihubke.online",m,int(h*.63),w-2*m,44*u,fg,False)
    if style=="seasonal":
        for i in range(18):
            x=(i*173+int(t*16))%w
            y=(i*311+int(t*32))%h
            if x < m or x > w-m:
                d.ellipse((x,y,x+5*u,y+5*u),fill=accent)
    text(d,"@malihubke",m,int(h*.90),w-2*m,26*u,fg,False)
    return im

def run(args):
    subprocess.run(args,check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path)
    p.add_argument("--out-dir",required=True,type=Path)
    p.add_argument("--preview",action="store_true",help="Half-resolution preview")
    a=p.parse_args()
    job=json.loads(a.job.read_text())
    validate(job)
    size=FORMATS[job.get("format","9:16")]
    if a.preview: size=tuple(v//2//2*2 for v in size)
    durations=[2,5,5,4,4]
    photo=ImageOps.exif_transpose(Image.open(job["photo"])).convert("RGB")
    photo.thumbnail((1800,1800))
    a.out_dir.mkdir(parents=True,exist_ok=True)
    silent=a.out_dir/"_render.mp4"
    output=a.out_dir/"video.mp4"
    w,h=size
    proc=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","fast","-pix_fmt","yuv420p",str(silent)],stdin=subprocess.PIPE)
    try:
        prev=None
        for scene,duration in enumerate(durations):
            for n in range(duration*FPS):
                t=n/FPS
                im=frame(job,photo,size,scene,t)
                if prev is not None and n<8:
                    im=Image.blend(prev,im,ease(n/8))
                proc.stdin.write(im.tobytes())
            prev=im
        proc.stdin.close()
        if proc.wait(): raise RuntimeError("Encoding failed")
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    music=job.get("music")
    audio=["-stream_loop","-1","-i",music] if music else ["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
    total=sum(durations)
    run(["ffmpeg","-y","-v","error","-i",str(silent),*audio,"-map","0:v","-map","1:a","-af",f"volume=0.3,afade=t=out:st={total-1.5}:d=1.5","-c:v","copy","-c:a","aac","-t",str(total),"-movflags","+faststart",str(output)])
    silent.unlink()
    frame(job,photo,size,1,3).save(a.out_dir/"cover.jpg")
    sheet=Image.new("RGB",(w//4*4,h//4*3))
    for i in range(12):
        sec=(i+.5)*total/12
        scene=0
        while sec>=durations[scene]:
            sec-=durations[scene]; scene+=1
        sheet.paste(frame(job,photo,size,scene,sec).resize((w//4,h//4)),(i%4*(w//4),i//4*(h//4)))
    sheet.save(a.out_dir/"contact_sheet.jpg")
    L=job["listing"]
    caption=f'{L["name"]} | {L["price"]}\nExplore on MaliHub Kenya: {job.get("listing_url","https://www.malihubke.online")}\n'
    for platform in ("facebook","instagram","tiktok","x"):
        (a.out_dir/f"{platform}.txt").write_text(caption,encoding="utf-8")

if __name__=="__main__":
    main()
