#!/usr/bin/env python3
"""Brand-neutral interaction and notification motion films using original supplied assets."""
import argparse,json,math,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageColor
import audio_studio

W,H,FPS=720,1280,30
def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def font(n,b=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def label(d,xy,s,n=24,fill='#18252B',b=False,anchor='la',width=580):
    while n>12 and d.textlength(s,font=font(n,b))>width:n-=1
    d.text(xy,s,font=font(n,b),fill=fill,anchor=anchor)
def card(im,box,r=25,fill='white'):
    x,y,X,Y=map(int,box);shadow=Image.new('RGBA',im.size)
    ImageDraw.Draw(shadow).rounded_rectangle((x,y+10,X,Y+10),r,fill=(0,0,0,65))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(13)))
    ImageDraw.Draw(im).rounded_rectangle((x,y,X,Y),r,fill=fill)
def photo(path,size):
    im=Image.open(path).convert('RGBA');im.thumbnail(size,Image.Resampling.LANCZOS);return im
def place(im,p,cx,cy):im.alpha_composite(p,(int(cx-p.width/2),int(cy-p.height/2)))
def render(j,out):
    mode=j.get('mode','shopping');brand=j['brand'];name=brand['name'];accent=brand.get('accent','#226E55');rgb=ImageColor.getrgb(accent)
    if mode not in ('shopping','notifications'):raise ValueError('Unknown mode')
    duration=float(j.get('duration',15))
    if not 8<=duration<=30:raise ValueError('Duration 8–30 seconds')
    total=round(duration*FPS);duration=total/FPS
    if mode=='shopping':
        products=j['products']
        if not 1<=len(products)<=4:raise ValueError('Supply one to four products')
        pics=[photo(p['image'],(720,720)) for p in products]
        query=j['query'];selected=products[0]
    else:
        notifications=j['notifications']
        if not 1<=len(notifications)<=6:raise ValueError('Supply one to six notifications')
    out.mkdir(parents=True,exist_ok=True)
    bg=Image.new('RGBA',(W,H));d=ImageDraw.Draw(bg)
    for y in range(H):
        q=y/H;d.line((0,y,W,y),fill=tuple(round(246*(1-q*.15)+c*q*.15) for c in rgb))
    proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast',str(out/'visual.mp4')],stdin=subprocess.PIPE)
    try:
        for i in range(total):
            t=i/total;im=bg.copy();d=ImageDraw.Draw(im)
            if t>=.86:
                label(d,(360,570),name,70,b=True,anchor='mm')
                label(d,(360,660),j['cta'],30,accent,True,'mm')
            elif mode=='notifications':
                label(d,(360,190),j['headline'],48,b=True,anchor='mm')
                for k,n in enumerate(notifications):
                    p=smooth((t-.08-k*.07)/.11)
                    if p<=0:continue
                    w=int(480+100*k/max(1,len(notifications)-1));y=int(360+k*100+180*(1-p)-max(0,t-.55)*290)
                    x=(W-w)//2;card(im,(x,y,x+w,y+90))
                    d=ImageDraw.Draw(im);d.ellipse((x+15,y+17,x+70,y+72),fill=accent)
                    label(d,(x+86,y+15),n['title'],25,b=True,width=w-105)
                    label(d,(x+86,y+49),n.get('detail',''),19,width=w-105)
                # Short damped camera kick, no shake during reading holds.
                for k in range(len(notifications)):
                    age=t-(.08+k*.07)
                    if 0<age<.045:
                        dx=int(7*math.sin(age*180)*(1-age/.045))
                        im=ImageOps.expand(im,border=10,fill=bg.getpixel((0,0))).crop((10+dx,10,W+10+dx,H+10))
            else:
                card(im,(126,110,594,1130),48,'#1D2528')
                d=ImageDraw.Draw(im);d.rounded_rectangle((138,122,582,1118),38,fill='#FAFAF8')
                d.rounded_rectangle((305,132,415,155),12,fill='#1D2528')
                label(d,(360,192),name,25,b=True,anchor='mm')
                if t<.24:
                    d.rounded_rectangle((157,230,563,292),18,fill='#E6EBE9')
                    count=int(smooth(t/.16)*len(query));label(d,(173,250),query[:count]+'|',24,width=365)
                    label(d,(165,325),'Suggestions',20,b=True)
                    if t>.1:label(d,(165,375),query,23,width=380)
                    for k,row in enumerate(('QWERTYUIOP','ASDFGHJKL','ZXCVBNM')):
                        for a,ch in enumerate(row):
                            x=157+(10-len(row))*19+a*40;y=870+k*55
                            d.rounded_rectangle((x,y,x+35,y+47),6,fill='#E2E6E5');label(d,(x+17,y+23),ch,18,anchor='mm')
                elif t<.43:
                    label(d,(160,235),query,24,b=True,width=395)
                    for k,p in enumerate(products):
                        x=158+k%2*205;y=320+k//2*250
                        d.rounded_rectangle((x,y,x+193,y+235),18,fill='#EDF0ED')
                        pp=pics[k].copy();pp.thumbnail((180,150));place(im,pp,x+96,y+85)
                        label(d,(x+9,y+166),p['name'],19,b=True,width=175)
                        label(d,(x+9,y+195),p.get('price',''),18,width=175)
                    # Highlight selected tile immediately before continuity transition.
                    if t>.38:
                        q=smooth((t-.38)/.05);d.rounded_rectangle((158,320,351,555),18,outline=accent,width=3)
                        pp=pics[0].copy();pp.thumbnail((int(180+210*q),int(150+180*q)))
                        place(im,pp,254+106*q,405+35*q)
                else:
                    q=smooth((t-.43)/.1);pp=pics[0].copy();pp.thumbnail((int(370+30*q),330))
                    scroll=int(200*smooth((t-.61)/.12))
                    place(im,pp,360,430-scroll)
                    # Mask device margins during scrolling.
                    d=ImageDraw.Draw(im)
                    d.rounded_rectangle((148,590-scroll,572,1008),25,fill='white')
                    label(d,(169,620-scroll),selected['name'],29,b=True,width=380)
                    label(d,(169,670-scroll),selected.get('price',''),27,accent,True,width=380)
                    for k,detail in enumerate(selected.get('details',[])[:3]):
                        label(d,(169,740-scroll+k*48),detail,20,width=380)
                    d.rounded_rectangle((158,1018,562,1085),20,fill=accent)
                    label(d,(360,1051),j.get('action','Add to cart') if t<.79 else j.get('confirmation','Added'),25,'white',True,'mm',380)
                    if .76<t<.8:
                        r=int(16+45*smooth((t-.76)/.04));d.ellipse((360-r,1051-r,360+r,1051+r),outline='white',width=3)
            if i==int(total*.92):im.convert('RGB').save(out/'cover.jpg')
            proc.stdin.write(im.convert('RGB').tobytes())
    finally:
        proc.stdin.close();rc=proc.wait()
    if rc:raise RuntimeError('Video encoding failed')
    events=[(.04,'click'),(.24,'whoosh'),(.4,'pop'),(.76,'click'),(.79,'chime'),(.86,'hit')] if mode=='shopping' else [(.08+k*.07,'pop') for k in range(len(notifications))]+[(.86,'hit')]
    audio={'duration':duration,'preset':j.get('music_preset','corporate'),'cues':[{'time':duration*t,'effect':fx,'gain':.18} for t,fx in events]}
    if j.get('music'):audio.update(preset='sfx-only',music=j['music'])
    audio_studio.export(audio,out/'audio.wav')
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(out/'visual.mp4'),'-i',str(out/'audio.wav'),'-c:v','copy','-c:a','aac','-movflags','+faststart','-shortest',str(out/'video.mp4')],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();render(json.loads(a.job.read_text()),a.out_dir)
