#!/usr/bin/env python3
"""MaliHub motion ad: real footage floating in a designed frame, not a raw capture.

The look is borrowed from the "hire me as an editor" spec ad format: a dark stage,
the real thing floating inside it with glow and a soft shadow, short type beats,
hard cuts, one music bed, a silent hard stop at the end.

Nothing here renders fake interface. Every frame of the product is the actual
capture, cropped to the part that matters and pushed around inside the frame.

Usage:
    python3 malihub-skill/motion_ad.py job.json --out-dir output/<slug>
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
BRAND = (214, 138, 82)
INK = (16, 16, 20)
WHITE = (255, 255, 255)

CARD_W = 880
CARD_H = 1100
CARD_X = (W - CARD_W) // 2
CARD_Y = 620

BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"]
REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
       "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"]


def font(size: int, bold: bool = True):
    for p in (BOLD if bold else REG):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wrap(draw, text, face, maxw):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=face) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def background(brand, beat) -> Image.Image:
    """Dark stage, brand bloom, framed card with glow and shadow, type chips."""
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)

    # vertical wash
    for y in range(H):
        t = y / H
        r = int(16 + 12 * t)
        g = int(16 + 7 * t)
        b = int(20 + 4 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # brand bloom behind the card
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W * 0.05, CARD_Y - 220, W * 0.95, CARD_Y + CARD_H + 120), fill=brand)
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    img = Image.blend(img, Image.blend(img, glow, 0.34), 0.55)

    # card shadow + rim, drawn under where the footage lands
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((CARD_X - 10, CARD_Y - 10, CARD_X + CARD_W + 10, CARD_Y + CARD_H + 10),
                         radius=54, fill=(0, 0, 0, 255))
    sh = card.filter(ImageFilter.GaussianBlur(48))
    img = Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB")
    img = Image.alpha_composite(img.convert("RGBA"), card).convert("RGB")

    d = ImageDraw.Draw(img)
    d.rounded_rectangle((CARD_X - 3, CARD_Y - 3, CARD_X + CARD_W + 3, CARD_Y + CARD_H + 3),
                        radius=46, outline=(255, 255, 255), width=7)

    # top type block
    kicker = beat.get("kicker") or ""
    head = beat.get("headline") or ""
    sub = beat.get("sub") or ""

    y = 150
    if kicker:
        kf = font(38, True)
        kw = d.textlength(kicker.upper(), font=kf)
        box = (72, y, 72 + kw + 56, y + 76)
        d.rounded_rectangle(box, radius=16, fill=brand)
        d.text((100, y + 18), kicker.upper(), font=kf, fill=INK)
        y += 110

    if head:
        size = 112
        while size > 60:
            f = font(size, True)
            lines = wrap(d, head, f, W - 144)
            if len(lines) <= 3:
                break
            size -= 6
        f = font(size, True)
        lines = wrap(d, head, f, W - 144)
        for ln in lines:
            d.text((72, y), ln, font=f, fill=WHITE)
            y += int(size * 1.12)
        y += 14

    if sub:
        sf = font(44, False)
        for ln in wrap(d, sub, sf, W - 144):
            d.text((72, y), ln, font=sf, fill=(206, 206, 214))
            y += 58

    # price chip near the bottom, clear of platform chrome
    price = beat.get("price") or ""
    if price:
        pf = font(78, True)
        tw = d.textlength(price, font=pf)
        box = (72, H - 380, 72 + tw + 100, H - 250)
        d.rounded_rectangle(box, radius=65, fill=WHITE)
        d.text((122, H - 370), price, font=pf, fill=INK)

    return img


def mask_png(path: Path):
    m = Image.new("L", (CARD_W, CARD_H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), radius=44, fill=255)
    m.save(path)


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def build_segment(src: Path, beat: dict, idx: int, work: Path) -> Path:
    dur = float(beat["duration"])
    fx, fy, fw, fh = beat["focus"]
    cx = int(fx * 1080)
    cy = int(fy * 1920)
    cw = int(fw * 1080)
    ch = int(fh * 1920)
    # keep the focus rect in the card's aspect so nothing stretches
    want = CARD_W / CARD_H
    if cw / ch > want:
        cw = int(ch * want)
    else:
        ch = int(cw / want)
    cx = max(0, min(1080 - cw, cx))

    bg = work / f"bg{idx:02d}.png"
    ms = work / f"mask{idx:02d}.png"
    background(BRAND, beat).save(bg)
    if not ms.exists():
        mask_png(ms)

    speed = float(beat.get("speed", 1.0))
    out = work / f"seg{idx:02d}.mp4"
    start = float(beat["in"])
    # slow drift keeps the stage alive without moving the product out of frame
    drift = float(beat.get("drift", 0.05))
    filt = (
        f"[0:v]crop={cw}:{ch}:{cx}:{cy},scale={CARD_W}:{CARD_H}:flags=lanczos,setsar=1,"
        f"fps={FPS},format=yuv420p[scr];"
        f"[2:v]format=gray[mk];"
        f"[scr][mk]alphamerge[s];"
        f"[1:v]scale={int(W*1.06)}:{int(H*1.06)},zoompan=z='1+{drift}*on/{int(dur*FPS)}':"
        f"d=1:x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':s={W}x{H}:fps={FPS},"
        f"trim=duration={dur},setpts=PTS-STARTPTS[bgd];"
        f"[bgd][s]overlay={CARD_X}:{CARD_Y}:shortest=1,format=yuv420p[v]"
    )
    run(["ffmpeg", "-y", "-v", "error",
         "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
         "-loop", "1", "-t", f"{dur:.3f}", "-i", str(bg),
         "-loop", "1", "-t", f"{dur:.3f}", "-i", str(ms),
         "-filter_complex", filt, "-map", "[v]", "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", "-an", str(out)])
    return out


def end_card(job: dict, work: Path) -> Path:
    img = background(BRAND, {})
    d = ImageDraw.Draw(img)
    # clear the stage, keep the frame
    d.rounded_rectangle((CARD_X + 8, CARD_Y + 8, CARD_X + CARD_W - 8, CARD_Y + CARD_H - 8),
                        radius=40, fill=(10, 10, 12))
    y = CARD_Y + 200
    for txt, face, col in (
        ("malihub", font(150, True), BRAND),
        ("kenya", font(120, True), WHITE),
    ):
        tw = d.textlength(txt, font=face)
        d.text(((W - tw) / 2, y), txt, font=face, fill=col)
        y += int(face.size * 1.15)
    y += 40
    url = job.get("url_display") or "malihubke.online"
    uf = font(56, True)
    tw = d.textlength(url, font=uf)
    d.text(((W - tw) / 2, y), url, font=uf, fill=WHITE)
    y += 120
    sub = job.get("end_sub") or "Verified sellers. Pay with M-Pesa."
    sf = font(40, False)
    for ln in wrap(d, sub, sf, CARD_W - 120):
        tw = d.textlength(ln, font=sf)
        d.text(((W - tw) / 2, y), ln, font=sf, fill=(200, 200, 210))
        y += 54

    p = work / "end.png"
    img.save(p)
    dur = 2.6
    out = work / "end.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{dur}", "-i", str(p),
         "-vf", f"scale={W}:{H},format=yuv420p", "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-an", str(out)])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--music-gain", type=float, default=0.30)
    a = ap.parse_args()
    job = json.loads(a.job.read_text())
    a.out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="motion-") as td:
        work = Path(td)
        segs = [build_segment(Path(job["source"]), b, i, work)
                for i, b in enumerate(job["beats"])]
        segs.append(end_card(job, work))

        lst = work / "list.txt"
        lst.write_text("".join(f"file '{s}'\n" for s in segs))
        silent = a.out_dir / "silent.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", str(lst), "-c", "copy", str(silent)])

        total = sum(float(b["duration"]) for b in job["beats"]) + 2.6
        music = Path(job["music"])
        final = a.out_dir / "video.mp4"
        fade_out = max(0.0, total - 1.9)
        run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-stream_loop", "-1",
             "-i", str(music), "-filter_complex",
             f"[1:a]atrim=0:{total:.2f},volume={a.music_gain},"
             f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out:.2f}:d=1.4[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(final)])
        silent.unlink(missing_ok=True)
        print(f"OK {final} {total:.2f}s")


if __name__ == "__main__":
    main()
