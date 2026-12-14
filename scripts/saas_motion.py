#!/usr/bin/env python3
"""Original SaaS motion renderer: layered phone, cards, type, orbital feature and brand reveal."""
import argparse, json, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageColor
import audio_studio

W,H,FPS=720,1280,30
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def ease(x): return 1-(1-max(0,min(1,x)))**3
def font(n,b=False): return ImageFont.truetype(BOLD if b else FONT,n)
def text(d,xy,s,n,c,b=False):
    f=font(n,b)
    while d.textlength(s,font=f)>W-100 and n>18:
        n-=2;f=font(n,b)
    d.text(xy,s,font=f,fill=c,anchor='mm')
def panel(im,box,fill,outline=None,r=30):
    shadow=Image.new('RGBA',im.size); q=ImageDraw.Draw(shadow)
    x,y,X,Y=map(int,box);q.rounded_rectangle((x,y+15,X,Y+15),r,fill=(0,0,0,95))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(22)))
    ImageDraw.Draw(im).rounded_rectangle((x,y,X,Y),r,fill=fill,outline=outline,width=2)
def render(job, out):
    out.mkdir(parents=True,exist_ok=True)
    brand=job['brand']; name=brand['name']; accent=ImageColor.getrgb(brand.get('accent','#42C8C0'))
    copy=job['copy']; alerts=job['notifications']; features=job['features']
    if not 1<=len(alerts)<=5 or not 1<=len(features)<=4: raise ValueError('Use 1-5 notifications and 1-4 features')
    duration=float(job.get('duration',15))
    if not 10<=duration<=30: raise ValueError('Duration 10-30 seconds')
    total=round(duration*FPS); duration=total/FPS
    cuts=[0,.22,.42,.56,.82,1]
    screen=None
    if job.get('screen'): screen=Image.open(job['screen']).convert('RGBA');screen.thumbnail((320,570))
    backgrounds=[]
    for dark in (False,True):
        im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
        for y in range(H):
            k=abs(y-H*.45)/H
            col=tuple(round(v*(1-k*.28)) for v in ((235,247,249) if not dark else (17,25,43)))
            d.line((0,y,W,y),fill=col)
        backgrounds.append(im)
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p',str(out/'visual.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(total):
            t=i/total; s=next(k for k in range(5) if cuts[k]<=t<cuts[k+1]); p=(t-cuts[s])/(cuts[s+1]-cuts[s]); e=ease(p*3)
            dark=s>=3; im=backgrounds[dark].copy();d=ImageDraw.Draw(im); ink='white' if dark else '#14243A'
            for j in range(5):
                radius=100+j*92+int(24*p)
                d.ellipse((360-radius,640-radius,360+radius,640+radius),outline=(35,55,76) if dark else (213,231,236),width=1)
            if s in (0,1):
                text(d,(360,205),copy['hook'] if s==0 else copy['problem'],49,ink,True)
                y=370+int(130*(1-e)); panel(im,(179,y,541,y+650),'#182437','#435B75',55)
                d=ImageDraw.Draw(im);d.rounded_rectangle((190,y+11,530,y+639),45,fill='#F8FAFC')
                if screen: im.alpha_composite(screen,(360-screen.width//2,y+45))
                else:
                    text(d,(360,y+100),name,32,'#16263C',True)
                    for j in range(4): d.rounded_rectangle((220,y+180+j*88,500,y+240+j*88),14,fill='#DDE8EF')
                if s==1:
                    for j,a in enumerate(alerts):
                        q=ease(p*4-j*.24); x=int(70+90*(j%2)+200*(1-q)); yy=330+j*130
                        if q>0:
                            panel(im,(x,yy,x+430,yy+100),'#FFFFFF','#C7DCDF',24)
                            d=ImageDraw.Draw(im);d.ellipse((x+20,yy+30,x+60,yy+70),fill=accent)
                            text(d,(x+245,yy+50),a,27,'#16263C',True)
            elif s==2:
                text(d,(360,605+int(45*(1-e))),copy['pivot'],66,ink,True)
                d.rounded_rectangle((190,685,190+int(340*e),694),4,fill=accent)
            elif s==3:
                text(d,(360,250),copy['benefit'],49,ink,True)
                glow=Image.new('RGBA',im.size);gd=ImageDraw.Draw(glow)
                r=75+int(12*math.sin(p*16));gd.ellipse((360-r,570-r,360+r,570+r),fill=(*accent,210))
                im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(45)));d=ImageDraw.Draw(im)
                d.ellipse((320,530,400,610),fill=accent)
                for j,a in enumerate(features):
                    q=ease(p*4-j*.3);yy=710+j*85
                    if q>0:
                        x=int(100+150*(1-q));panel(im,(x,yy,x+520,yy+67),'#25384D','#4D667D',17)
                        text(ImageDraw.Draw(im),(x+260,yy+33),a,28,'white')
            else:
                text(d,(360,580+int(55*(1-e))),name,75,ink,True)
                text(d,(360,685),copy['cta'],34,accent,True)
            if i==int(total*.9): im.convert('RGB').save(out/'cover.jpg')
            proc.stdin.write(im.convert('RGB').tobytes())
    finally:
        proc.stdin.close(); rc=proc.wait()
    if rc: raise RuntimeError('Visual render failed')
    cues=[{'time':round(duration*x,3),'effect':fx,'gain':g} for x,fx,g in [(0.04,'click',.12),(.22,'whoosh',.12),(.42,'hit',.28),(.56,'rise',.12),(.82,'chime',.22)]]
    audio={'duration':duration,'preset':job.get('music_preset','cinematic'),'cues':cues}
    if job.get('music'): audio.update(music=job['music'],preset='sfx-only')
    audio_studio.export(audio,out/'audio.wav')
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(out/'visual.mp4'),'-i',str(out/'audio.wav'),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(out/'video.mp4')],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('--out-dir',type=Path,required=True)
    a=p.parse_args();render(json.loads(a.job.read_text()),a.out_dir)
