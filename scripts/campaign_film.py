#!/usr/bin/env python3
"""Brand campaigns: original catalog, story and rhythm cuts with timed audio."""
import argparse
import json
import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
from audio_studio import export, PRESETS

W,H=720,1280
O="#ef7d32"; D="#171412"; C="#f8f2e9"
def font(n): return ImageFont.truetype("DejaVuSans-Bold.ttf",max(8,int(n)))
def text(d,s,y,n,c=D):
    s=str(s)
    while n>10 and d.textlength(s,font=font(n))>W-80: n-=2
    d.text((W//2,y),s,font=font(n),fill=c,anchor="mt")
def ease(x): return 1-(1-max(0,min(1,x)))**3
def card(pic,name,ink=D,accent=O,label="Explore listing"):
    im=Image.new("RGBA",(280,350));d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,279,349),24,fill="white")
    photo=ImageOps.contain(pic,(258,260));im.paste(photo,((280-photo.width)//2,14+(260-photo.height)//2))
    n=23
    while n>10 and d.textlength(name,font=font(n))>250:n-=1
    d.text((15,291),name,font=font(n),fill=ink)
    d.text((15,322),label,font=font(15),fill=accent)
    return im
def put(im,layer,x,y,s=1,angle=0):
    layer=layer.resize((max(1,int(layer.width*s)),max(1,int(layer.height*s))),Image.Resampling.BICUBIC).rotate(angle,Image.Resampling.BICUBIC,expand=True)
    x=int(x-layer.width/2);y=int(y-layer.height/2)
    shadow=Image.new("RGBA",(layer.width+40,layer.height+40));shadow.paste((0,0,0,95),(20,20,20+layer.width,20+layer.height),layer.getchannel("A"))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)),(x-20,y-10));im.alpha_composite(layer,(x,y))
def render(job,out,preview=False):
    style=job.get("style","catalog")
    if style not in ("catalog","story","rhythm"):raise ValueError("Unknown campaign style")
    brand=job.get("brand",{})
    name=brand.get("name","MaliHub")
    custom="brand" in job
    if custom and not brand.get("name"):raise ValueError("Custom brand requires name")
    header=brand.get("header",name.upper() if custom else "MALIHUB / KENYA")
    url=brand.get("url","" if custom else "malihubke.online")
    cta=brand.get("cta","Learn more" if custom else "Explore the marketplace")
    accent=brand.get("accent",O);dark_color=brand.get("dark",D);light=brand.get("light",C)
    from PIL import ImageColor
    for color in (accent,dark_color,light):ImageColor.getrgb(color)
    catalog=job.get("headlines",["Discover more.","Explore the details.","Find your favourite."] if custom else ["Better finds.","Discover more.","Find your favourite."])
    rhythm=job.get("rhythm_headlines",["DISCOVER.","EXPLORE.","CONNECT."] if custom else ["SHOP.","DISCOVER.","CONNECT."])
    if len(catalog)!=3 or len(rhythm)!=3:raise ValueError("Supply three headlines per style")
    items=job["products"]
    if not 2<=len(items)<=8:raise ValueError("Supply 2-8 real product photos with names")
    cards=[card(Image.open(x["photo"]).convert("RGB"),x["name"],ink=dark_color,accent=accent,label=brand.get("card_label","Explore" if custom else "Explore listing")) for x in items]
    logo=Image.open(job["logo"]).convert("RGBA") if job.get("logo") else None
    lines=job.get("story",["Everyday needs.","New possibilities.","Find what fits your life."])
    if len(lines)!=3:raise ValueError("Story must have exactly three short lines")
    audio=dict(job.get("audio",{}));audio.setdefault("preset",{"catalog":"house","story":"cinematic","rhythm":"afro-groove"}[style])
    bpm=float(audio.get("bpm",PRESETS[audio["preset"]][0]))
    if not 40<=bpm<=200:raise ValueError("BPM must be 40-200")
    # Generated music has known beat grid; external tracks require user-supplied BPM.
    beats_per_scene=4 if style=="rhythm" else 6 if style=="story" else 5
    section=round(60/bpm*beats_per_scene*30);count=section*4;duration=count/30
    audio["duration"]=duration
    audio.setdefault("cues",[{"time":i*section/30,"effect":"hit" if style=="rhythm" else "whoosh","gain":.12} for i in range(1,4)])
    out=Path(out);out.mkdir(parents=True,exist_ok=True);size=(360,640) if preview else (W,H)
    def frame(i):
        s=i//section;u=(i%section)/30;p=ease(u/.55);dark=s in (0,3) or style=="story"
        im=Image.new("RGBA",(W,H),dark_color if dark else light);d=ImageDraw.Draw(im);fg=light if dark else dark_color
        text(d,header,78,24,fg)
        if s==3:
            if logo:put(im,logo,360,430,.55*max(.01,p)*250/max(logo.size))
            text(d,name,575,100,fg);text(d,cta,745,39,accent)
        elif style=="story":
            text(d,lines[s],250+int(50*(1-p)),70,fg)
            if s>0:
                for j in range(min(3,len(cards))):
                    q=ease((u-j*.15)/.65)
                    put(im,cards[(s+j)%len(cards)],360+(j-1)*180*q,795+(1-q)*500,.86,(j-1)*10*q)
        elif style=="catalog":
            text(d,catalog[s],210,67,fg)
            for j in range(min(4,len(cards))):
                q=ease((u-j*.13)/.65);put(im,cards[(s+j)%len(cards)],190+j%2*340,580+j//2*350+(1-q)*700,.9,(-1 if j%2 else 1)*3)
        else:
            idx=int(i/(30*60/bpm))%len(cards);phase=(i/(30*60/bpm))%1
            text(d,rhythm[s],230,105,fg)
            put(im,cards[idx],360,750,1.45+.15*math.exp(-phase*8),4*math.sin(phase*math.pi))
        d=ImageDraw.Draw(im);text(d,url,1170,25,fg) if url else None
        d.rectangle((70,1225,70+int(580*i/count),1230),fill=accent)
        return im.convert("RGB").resize(size,Image.Resampling.LANCZOS)
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp);wav=tmp/"audio.wav";meta=export(audio,wav)
        proc=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{size[0]}x{size[1]}","-r","30","-i","-","-c:v","libx264","-preset","fast","-pix_fmt","yuv420p",str(tmp/"silent.mp4")],stdin=subprocess.PIPE)
        try:
            for i in range(count):proc.stdin.write(frame(i).tobytes())
            proc.stdin.close()
            if proc.wait():raise RuntimeError("Render failed")
        except BaseException:
            proc.kill();proc.wait();raise
        subprocess.run(["ffmpeg","-y","-v","error","-i",str(tmp/"silent.mp4"),"-i",str(wav),"-c:v","copy","-c:a","aac","-movflags","+faststart",str(out/"video.mp4")],check=True)
    frame(section+section//2).save(out/"cover.jpg")
    sheet=Image.new("RGB",(720,640))
    for i in range(4):sheet.paste(frame(i*section+section//2).resize((180,320)),(i*180,160))
    sheet.save(out/"contact_sheet.jpg")
    (out/"audio.json").write_text(json.dumps(meta,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("job",type=Path);p.add_argument("--out-dir",required=True);p.add_argument("--preview",action="store_true")
    a=p.parse_args();render(json.loads(a.job.read_text()),a.out_dir,a.preview)
