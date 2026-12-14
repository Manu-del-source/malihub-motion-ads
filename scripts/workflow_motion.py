#!/usr/bin/env python3
"""Original interface workflow demo: typing, cursor, progress and expanding result."""
import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from finish_ad import finish

W,H=1080,1920
FPS=30
DURATION=15

@lru_cache(maxsize=128)
def font(n,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",n)

def e(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def lerp(a,b,t):
    return round(a+(b-a)*t)

def text(d,xy,s,size,fill,bold=False,anchor="mm",width=900):
    while size>22 and font(size,bold).getlength(s)>width:size-=2
    if font(size,bold).getlength(s)>width:raise ValueError("Shorten text: "+s)
    d.text(xy,s,font=font(size,bold),fill=fill,anchor=anchor)

def cursor(im,x,y):
    d=ImageDraw.Draw(im)
    p=[(x,y),(x+8,y+105),(x+35,y+83),(x+58,y+126),(x+77,y+116),(x+54,y+73),(x+91,y+69)]
    d.polygon(p,fill="#ffffff",outline="#18212d",width=6)
    d.line(p+[p[0]],fill="#18212d",width=6)

def pane(im,box,r=35,fill="#ffffff"):
    d=ImageDraw.Draw(im)
    x,y,x2,y2=box
    d.rounded_rectangle((x+5,y+13,x2+5,y2+13),radius=r,fill="#d3dce5")
    d.rounded_rectangle(box,radius=r,fill=fill)

def photo(im,p,box):
    x,y,x2,y2=box
    q=ImageOps.contain(p,(x2-x,y2-y),Image.Resampling.LANCZOS)
    im.paste(q,(x+(x2-x-q.width)//2,y+(y2-y-q.height)//2))

class Workflow:
    def __init__(self,j):
        for k in ("brand","hook","query","progress","result","cta"):
            if not isinstance(j[k],str) or not j[k].strip() or "\n" in j[k]:
                raise ValueError("Use short single-line copy for "+k)
        if not 2<=len(j["items"])<=4:raise ValueError("Use 2–4 items")
        self.j=j
        self.accent=j.get("accent","#2457d6")
        self.pics=[Image.open(i["image"]).convert("RGB") for i in j["items"]]
        for i in j["items"]:
            if not isinstance(i["name"],str) or not i["name"].strip():raise ValueError("Missing item name")
    def frame(self,t):
        j=self.j
        a=self.accent
        im=Image.new("RGB",(W,H),"#edf2f6")
        d=ImageDraw.Draw(im)
        text(d,(70,130),j["brand"],43,"#152333",True,"lm",width=780)
        if t<3.5:
            text(d,(540,520),j["hook"],75,"#152333",True)
            q=e(t/.6)
            y=lerp(940,790,q)
            pane(im,(86,y,994,y+218))
            d=ImageDraw.Draw(im)
            n=round(len(j["query"])*e((t-.5)/1.7))
            text(d,(132,y+105),j["query"][:n],49,"#273443",False,"lm",width=665)
            if t<2.3 and int(t*5)%2==0:
                x=132+min(665,font(49).getlength(j["query"][:n]))
                d.line((x,y+75,x,y+135),fill=a,width=4)
            d.ellipse((834,y+51,950,y+167),fill=a)
            d.line((867,y+109,918,y+109),fill="white",width=8)
            d.line((899,y+91,918,y+109,899,y+127),fill="white",width=8,joint="curve")
            if t>2.1:cursor(im,lerp(1020,894,e((t-2.1)/.6)),lerp(1330,y+110,e((t-2.1)/.6)))
        elif t<5.5:
            u=t-3.5
            p=e(u/1.7)
            text(d,(540,700),j["progress"],64,"#152333",True)
            d.rounded_rectangle((140,905,940,934),radius=15,fill="#d6e0e9")
            if p>0:d.rounded_rectangle((140,905,140+round(800*p),934),radius=15,fill=a)
            text(d,(540,1030),f"{round(100*p)}%",64,a,True)
        elif t<10.6:
            u=t-5.5
            p=e(u/.64)
            # A reveal expands from the previous progress track into a full result.
            y=lerp(905,310,p); bottom=lerp(934,1635,p)
            pane(im,(62,y,1018,bottom),40)
            if p>.93:
                d=ImageDraw.Draw(im)
                text(d,(104,420),j["result"],63,"#152333",True,"lm",width=835)
                for k,item in enumerate(j["items"]):
                    row,col=divmod(k,2)
                    f=e((u-.65-k*.16)/.42)
                    x=104+col*445; yy=540+row*500+round((1-f)*90)
                    if f>0:
                        d.rounded_rectangle((x,yy,x+405,yy+446),radius=25,fill="#f6f8fa")
                        photo(im,self.pics[k],(x+16,yy+12,x+389,yy+338))
                        d=ImageDraw.Draw(im)
                        text(d,(x+202,yy+389),item["name"],35,"#152333",True,width=375)
                if u>3.4:cursor(im,lerp(1050,330,e((u-3.4)/.8)),lerp(1620,850,e((u-3.4)/.8)))
        elif t<12.6:
            # Focused selection: full-width image, not fabricated checkout or stock.
            u=t-10.6
            p=e(u/.5)
            box=(lerp(104,70,p),lerp(540,385,p),lerp(509,1010,p),lerp(986,1450,p))
            pane(im,box,36)
            photo(im,self.pics[0],(box[0]+24,box[1]+24,box[2]-24,lerp(878,1200,p)))
            if p>.8:
                d=ImageDraw.Draw(im)
                text(d,(540,1320),j["items"][0]["name"],62,"#152333",True)
                text(d,(540,1560),j.get("detail","Explore the details"),43,a,True)
        else:
            u=t-12.6
            z=e(u/.65)
            d.rectangle((0,lerp(H,0,z),W,H),fill=a)
            if z>.96:
                text(d,(540,845),j["brand"],130,"#ffffff",True)
                text(d,(540,1040),j["cta"],53,"#ffffff")
        return im

def render(j,out):
    flow=Workflow(j)
    out.mkdir(parents=True,exist_ok=True)
    visual=out/"visual.mp4"
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",str(visual)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for f in range(FPS*DURATION):p.stdin.write(flow.frame(f/FPS).tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError("Render failed")
    config={"video":str(visual),"format":"9:16","preset":j.get("music_preset","corporate"),"bpm":120,
            "events":[{"frame":20,"effect":"click","gain":.12},{"frame":83,"effect":"click","gain":.2},
                      {"frame":105,"effect":"pop","gain":.16},{"frame":165,"effect":"whoosh","lead":.2,"gain":.12},
                      {"frame":188,"effect":"hit","gain":.19},{"frame":318,"effect":"click","gain":.15},
                      {"frame":378,"effect":"rise","lead":.5,"gain":.12},{"frame":398,"effect":"chime","gain":.15}]}
    if j.get("music"):
        config.update(music=j["music"],preset="sfx-only")
    return finish(config,out/"master")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path)
    p.add_argument("--out-dir",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(render(json.loads(a.job.read_text()),a.out_dir),indent=2))
