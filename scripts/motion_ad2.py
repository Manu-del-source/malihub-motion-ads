#!/usr/bin/env python3
"""MaliHub motion ad v2: frame-accurate compositing so the motion feels edited.

v1 leaned on ffmpeg filters, which can only do one static crop and one push per
beat. A human editor does not work that way: the frame moves, the type arrives,
the card breathes. So this renders every frame in PIL and pipes it to x264.

What a beat does now, all of it per frame:
  - the card enters with a fast ease-out settle (first beat only gets a punch)
  - card scale and vertical position change beat to beat, so shot size varies
  - a light sweep crosses the card once per beat, off the rim
  - the type slides up 28px with an ease-out fade, then holds dead still
  - the price chip pops half a frame after the headline
  - cut points snap to a music grid so the cuts ride the beat

Usage:
    python3 malihub-skill/motion_ad2.py job.json --out-dir out/
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
BRAND = (214, 138, 82)
INK = (16, 16, 20)
WHITE = (255, 255, 255)
MUTED = (206, 206, 214)

CARD_W, CARD_H = 880, 1100
CARD_X = (W - CARD_W) // 2
CARD_Y = 620
RADIUS = 44

BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"]
REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
       "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"]


def font(size: int, bold: bool = True):
    for p in (BOLD if bold else REG):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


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


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return m


def stage(brand) -> Image.Image:
    """Static dark stage with the brand bloom. Card area stays empty."""
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(17 + 12 * t), int(16 + 7 * t), int(21 + 5 * t)))

    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W * 0.02, CARD_Y - 260, W * 0.98, CARD_Y + CARD_H + 160),
                                fill=brand)
    glow = glow.filter(ImageFilter.GaussianBlur(200))
    img = Image.blend(img, Image.blend(img, glow, 0.30), 0.6)
    return img


def card_shadow() -> Image.Image:
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        (CARD_X - 12, CARD_Y - 12, CARD_X + CARD_W + 12, CARD_Y + CARD_H + 12),
        radius=RADIUS + 10, fill=(0, 0, 0, 235))
    return sh.filter(ImageFilter.GaussianBlur(46))


def card_rim() -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle(
        (CARD_X - 4, CARD_Y - 4, CARD_X + CARD_W + 4, CARD_Y + CARD_H + 4),
        radius=RADIUS + 6, outline=(255, 255, 255, 255), width=7)
    return im


def sweep() -> Image.Image:
    """A soft vertical light band, wider than the card, moved across it."""
    bw = 260
    band = Image.new("L", (bw, 1), 0)
    for x in range(bw):
        v = math.sin(math.pi * x / bw) ** 2
        band.putpixel((x, 0), int(90 * v))
    band = band.resize((bw, CARD_H + 200))
    layer = Image.new("RGBA", (bw, CARD_H + 200), (255, 255, 255, 0))
    layer.putalpha(band)
    return layer


def type_layer(beat: dict, scale: float) -> tuple[Image.Image, float, Image.Image | None]:
    """Transparent full-frame layer with the beat's type, plus the chip layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    kicker = beat.get("kicker") or ""
    head = beat.get("headline") or ""
    sub = beat.get("sub") or ""

    # type sits above the card, but the card can sit lower or higher per beat
    top = int(150 * scale) + (CARD_Y - 620)
    y = top

    if kicker:
        kf = font(38, True)
        kw = d.textlength(kicker.upper(), font=kf)
        box = (72, y, 72 + kw + 56, y + 76)
        d.rounded_rectangle(box, radius=16, fill=(*BRAND, 255))
        d.text((100, y + 18), kicker.upper(), font=kf, fill=INK)
        y += 110

    if head:
        size = int(112 * scale)
        floor = int(60 * scale)
        while size > floor:
            f = font(size, True)
            if len(wrap(d, head, f, W - 144)) <= 3:
                break
            size -= 6
        f = font(size, True)
        for ln in wrap(d, head, f, W - 144):
            d.text((72, y), ln, font=f, fill=WHITE)
            y += int(size * 1.12)
        y += 14

    if sub:
        sf = font(44, False)
        for ln in wrap(d, sub, sf, W - 144):
            d.text((72, y), ln, font=sf, fill=MUTED)
            y += 58

    price = beat.get("price") or ""
    chip = None
    if price:
        chip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(chip)
        pf = font(78, True)
        tw = cd.textlength(price, font=pf)
        box = (72, H - 390, 72 + tw + 100, H - 258)
        cd.rounded_rectangle(box, radius=66, fill=(255, 255, 255, 255))
        cd.text((122, H - 382), price, font=pf, fill=INK)

    return layer, float(y), chip


def with_alpha(img: Image.Image, a: float) -> Image.Image:
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out


def card_stream(src: Path, beat: dict, dur_s: float, work: Path, idx: int):
    """Decoded RGB frames of the beat's crop, at card size, one call per beat."""
    fx, fy, fw, fh = beat["focus"]
    cx, cy = int(fx * 1080), int(fy * 1920)
    cw, ch = int(fw * 1080), int(fh * 1920)
    want = CARD_W / CARD_H
    if cw / ch > want:
        cw = max(2, int(ch * want))
    else:
        ch = max(2, int(cw / want))
    cx = max(0, min(1080 - cw, cx))
    cy = max(0, min(1920 - ch, cy))
    n = max(1, int(round(dur_s * FPS)))
    cmd = ["ffmpeg", "-v", "error",
           "-ss", f"{float(beat['in']):.3f}", "-t", f"{dur_s:.3f}", "-i", str(src),
           "-vf", f"crop={cw}:{ch}:{cx}:{cy},scale={CARD_W}:{CARD_H}:flags=lanczos,fps={FPS}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = CARD_W * CARD_H * 3
    for i in range(n):
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield Image.frombytes("RGB", (CARD_W, CARD_H), buf), i, n
    p.stdout.close()
    p.wait()


def build(job: dict, out_dir: Path, music_gain: float):
    grid = float(job.get("grid_seconds") or 0.0)
    beats = job["beats"]
    beats = [dict(b) for b in beats]
    if grid > 0:
        for b in beats:
            b["duration"] = max(1, round(float(b["duration"]) / grid)) * grid

    src = Path(job["source"])
    brand = BRAND
    stage_img = stage(brand)
    shadow = card_shadow()
    rim = card_rim()
    mask = rounded_mask((CARD_W, CARD_H), RADIUS)
    band = sweep()

    base = stage_img.convert("RGBA")
    base = Image.alpha_composite(base, shadow)
    base = Image.alpha_composite(base, rim)
    base = base.convert("RGB")
    bg_path = out_dir / "_stage.png"
    base.save(bg_path)

    silent = out_dir / "silent.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", str(silent)],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    total_written = 0
    with tempfile.TemporaryDirectory(prefix="ma2-") as td:
        work = Path(td)
        for idx, beat in enumerate(beats):
            dur = float(beat["duration"])
            pop = float(beat.get("card_scale", 1.0))
            y_off = float(beat.get("card_y", 0.0))
            punch = bool(beat.get("punch")) and idx == 0
            tlayer, _, chip = type_layer(beat, 1.0)
            slide = 30.0
            type_dur = 0.34
            chip_delay = 0.10

            frames_written = 0
            for card, i, n in card_stream(src, beat, dur, work, idx):
                t = i / FPS
                frame = base.copy()

                # card scale: punch settles on the first beat, others hold
                s = pop
                if punch:
                    s = pop * (1.055 - 0.055 * ease_out(t / 0.45))
                cw = int(CARD_W * s)
                ch = int(CARD_H * s)
                cx = CARD_X + (CARD_W - cw) // 2
                cy = int(CARD_Y + y_off + (CARD_H - ch) // 2)

                cc = card.resize((cw, ch), Image.LANCZOS)
                mm = mask.resize((cw, ch), Image.LANCZOS)
                frame.paste(cc, (cx, cy), mm)

                # light sweep across the card, off the rim, once per beat
                sw = int((CARD_W + 400) * ease_out(min(1.0, t / max(0.7, dur * 0.65))))
                if sw < CARD_W + 200:
                    pos = cx - 200 + sw
                    frame.paste(band, (pos, cy - 100), band)

                # type: slide up with an ease-out fade, then holds
                a = ease_out(t / type_dur)
                tl = with_alpha(tlayer, a)
                frame.paste(tl, (0, int(slide * (1 - a))), tl)

                if chip is not None:
                    ca = ease_out(max(0.0, (t - chip_delay) / type_dur))
                    if ca > 0:
                        cl = with_alpha(chip, ca)
                        frame.paste(cl, (0, int(24 * (1 - ca))), cl)

                enc.stdin.write(frame.tobytes())
                frames_written += 1
                total_written += 1

            # hold the last card frame if the decode ran a hair short
            want = int(round(dur * FPS))
            if frames_written and frames_written < want:
                for _ in range(want - frames_written):
                    enc.stdin.write(frame.tobytes())
                    total_written += 1

        # end card
        enddur = float(job.get("end_seconds", 2.6))
        end_img = end_card(job, brand)
        for i in range(int(round(enddur * FPS))):
            t = i / FPS
            fr = Image.new("RGB", (W, H), INK)
            a = ease_out(t / 0.4)
            fr.paste(end_img, (0, int(18 * (1 - a))))
            enc.stdin.write(fr.tobytes())
            total_written += 1

    bg_path.unlink(missing_ok=True)
    enc.stdin.close()
    enc.wait()

    total = total_written / FPS
    music = Path(job["music"])
    final = out_dir / "video.mp4"
    fade_out = max(0.0, total - 1.9)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-stream_loop", "-1",
         "-i", str(music), "-filter_complex",
         f"[1:a]atrim=0:{total:.2f},asetpts=N/SR/TB,volume={music_gain},"
         f"afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out:.2f}:d=1.4[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-shortest", "-movflags", "+faststart", str(final)], check=True)
    silent.unlink(missing_ok=True)
    print(f"OK {final} {total:.2f}s")


def end_card(job: dict, brand) -> Image.Image:
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(17 + 10 * t), int(16 + 6 * t), int(21 + 4 * t)))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W * 0.1, H * 0.30, W * 0.9, H * 0.72), fill=brand)
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    img = Image.blend(img, Image.blend(img, glow, 0.28), 0.6)
    d = ImageDraw.Draw(img)

    y = 560
    for txt, face, col in (("malihub", font(150, True), BRAND),
                           ("kenya", font(120, True), WHITE)):
        tw = d.textlength(txt, font=face)
        d.text(((W - tw) / 2, y), txt, font=face, fill=col)
        y += int(face.size * 1.12)
    y += 70
    url = job.get("url_display") or "malihubke.online"
    uf = font(56, True)
    d.text(((W - d.textlength(url, font=uf)) / 2, y), url, font=uf, fill=WHITE)
    y += 130
    sub = job.get("end_sub") or "Verified sellers. Pay with M-Pesa."
    sf = font(40, False)
    for ln in wrap(d, sub, sf, W - 200):
        d.text(((W - d.textlength(ln, font=sf)) / 2, y), ln, font=sf, fill=MUTED)
        y += 54
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--music-gain", type=float, default=0.30)
    a = ap.parse_args()
    job = json.loads(a.job.read_text())
    a.out_dir.mkdir(parents=True, exist_ok=True)
    build(job, a.out_dir, a.music_gain)


if __name__ == "__main__":
    main()
