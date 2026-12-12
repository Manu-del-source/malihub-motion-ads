#!/usr/bin/env python3
"""Brand-neutral minimalist UI choreography; conceptual, not a real UI recording."""
import argparse
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from finish_ad import finish

W,H=1080,1920
FPS=30
DURATION=15
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def mix(a,b,t):
    return a+(b-a)*t

def font(size,bold=False):
    return ImageFont.truetype(BOLD if bold else FONT,int(size))

def label(layer,xy,value,size,color,bold=False,anchor="mm",opacity=1):
    d=ImageDraw.Draw(layer)
    f=font(size,bold)
    d.text(xy,value,font=f,fill=(*color,round(255*max(0,min(1,opacity)))),anchor=anchor)

def fit_text(value,max_width,size,bold=False):
    while size>24 and font(size,bold).getlength(value)>max_width:
        size-=2
    if font(size,bold).getlength(value)>max_width:
        raise ValueError("Text too long: "+value)
    return size

def rgb(color):
    from PIL import ImageColor
    return ImageColor.getrgb(color)

def tile(photo,size):
    result=Image.new("RGBA",(size,size),(245,246,248,255))
    pic=ImageOps.contain(photo,(int(size*.9),int(size*.9)),Image.Resampling.LANCZOS)
    result.paste(pic,((size-pic.width)//2,(size-pic.height)//2))
    mask=Image.new("L",(size,size))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,size-1,size-1),radius=int(size*.16),fill=255)
    result.putalpha(mask)
    return result

class Film:
    def __init__(self,job):
        self.brand=job["brand"]
        self.accent=rgb(job.get("accent","#3778d5"))
        self.ink=rgb(job.get("ink","#152235"))
        self.bg=rgb(job.get("background","#f7f8fb"))
        self.hook=job["hook"]
        self.action=job["action"]
        self.result=job["result"]
        self.words=job["features"]
        self.cta=job["cta"]
        self.images=[Image.open(p).convert("RGB") for p in job["images"]]
        if not 3<=len(self.images)<=8 or not 2<=len(self.words)<=5:
            raise ValueError("Use 3–8 images and 2–5 features")
        for value in [self.brand,self.hook,self.action,self.result,self.cta,*self.words]:
            if not isinstance(value,str) or not value.strip() or "\n" in value:
                raise ValueError("Use nonempty single-line copy")
        self.tiles=[tile(p,240) for p in self.images]
    def frame(self,t):
        im=Image.new("RGBA",(W,H),(*self.bg,255))
        d=ImageDraw.Draw(im)
        label(im,(78,142),self.brand,40,self.ink,True,"lm")
        # Phase 1: orbiting depth-scaled images settle into an arc.
        if t<4.5:
            p=smooth(t/.6)
            for i,photo in enumerate(self.tiles):
                angle=2*math.pi*i/len(self.tiles)+t*.75
                depth=(math.cos(angle)+1)/2
                s=int(mix(135,245,depth))
                x=540+395*math.sin(angle)
                y=940+540*math.cos(angle)
                q=photo.resize((s,s),Image.Resampling.LANCZOS)
                if depth<.3:q=q.filter(ImageFilter.GaussianBlur(2))
                q.putalpha(q.getchannel("A").point(lambda a:int(a*p*mix(.65,1,depth))))
                im.alpha_composite(q,(round(x-s/2),round(y-s/2)))
            # opaque central panel keeps text legible amid moving tiles
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((105,815,975,1065),radius=100,fill=(*self.bg,255))
            label(im,(540,940),self.hook,fit_text(self.hook,810,78,True),self.ink,True)
        # Phase 2: pill expands, click ripple, then changes status.
        elif t<8:
            u=t-4.5
            p=smooth(u/.55)
            w=int(mix(140,770,p))
            if u>1.6:w=int(mix(770,630,smooth((u-1.6)/.55)))
            x=540-w//2
            d.rounded_rectangle((x,845,x+w,1035),radius=95,fill=(*self.accent,255))
            if u<1.6:
                if p>.8:label(im,(540,940),self.action,fit_text(self.action,620,67,True),(255,255,255),True)
            elif u>1.9:
                label(im,(540,940),self.result,fit_text(self.result,540,60,True),(255,255,255),True)
            if .95<u<1.55:
                r=int(mix(20,130,smooth((u-.95)/.6)))
                ripple=Image.new("RGBA",(W,H))
                ImageDraw.Draw(ripple).ellipse((540-r,940-r,540+r,940+r),outline=(*self.ink,int(190*(1-(u-.95)/.6))),width=5)
                im.alpha_composite(ripple)
        # Phase 3: a clipped, edge-faded word reel, not a stack of cards.
        elif t<12:
            u=t-8
            pos=(len(self.words)-1)*smooth(u/3.3)
            panel=Image.new("RGBA",(W,550))
            for i,word in enumerate(self.words):
                dy=(i-pos)*166
                opacity=max(0,1-abs(dy)/250)
                label(panel,(540,275+dy),word,fit_text(word,900,96,True),self.ink,True,opacity=opacity)
            im.alpha_composite(panel,(0,665))
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((475,1260,605,1274),radius=7,fill=(*self.accent,255))
        # Phase 4: graphic aperture into independent brand lockup.
        else:
            u=t-12
            r=int(1450*smooth(u/.65))
            d.ellipse((540-r,940-r,540+r,940+r),fill=(*self.accent,255))
            if u>.48:
                label(im,(540,875),self.brand,fit_text(self.brand,940,140,True),(255,255,255),True,opacity=smooth((u-.48)/.4))
                label(im,(540,1050),self.cta,fit_text(self.cta,930,58),(255,255,255),opacity=smooth((u-.65)/.4))
        return im.convert("RGB")

def render(job,out):
    film=Film(job)
    out.mkdir(parents=True,exist_ok=True)
    visual=out/"visual.mp4"
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",str(visual)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for frame in range(DURATION*FPS):
            proc.stdin.write(film.frame(frame/FPS).tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Visual render failed")
    config={"video":str(visual),"format":"9:16","preset":job.get("music_preset","corporate"),"bpm":120,
            "events":[{"frame":0,"effect":"pop","gain":.15},{"frame":135,"effect":"whoosh","lead":.15,"gain":.13},
                      {"frame":164,"effect":"click","gain":.17},{"frame":192,"effect":"chime","gain":.13},
                      {"frame":240,"effect":"whoosh","lead":.15,"gain":.13},
                      {"frame":360,"effect":"rise","lead":.55,"gain":.13},{"frame":379,"effect":"hit","gain":.23}]}
    if job.get("music"):
        config["music"]=job["music"]
        config["preset"]="sfx-only"
    return finish(config,out/"master")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(render(json.loads(a.job.read_text()),a.out_dir),indent=2))
