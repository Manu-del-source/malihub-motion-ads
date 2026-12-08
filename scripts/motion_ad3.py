#!/usr/bin/env python3
"""MaliHub motion graphics ads: scenes drawn from shapes, not crops of a page.

This is the reel format. Each scene is built in PIL frame by frame with real
easing and springs, so cards assemble, badges slam, chips tick and the phone
bezel holds actual footage. Nothing here invents a brand or a fake screen: the
"payment confirmed" panel is MaliHub's own words, and every product photo is
the listing's own image.

Scene types (job["scenes"], rendered in order):
  title     big type on dark, accent underline drawing in
  listing   a drawn product card assembling: photo panel, name, price row, chips
  phone     real capture inside a bezelled phone, caption under it
  price     the number slamming in with an accent ring, no other text
  confirm   a MaliHub checkout panel: green tick, "Payment confirmed", row details
  ticker    three lines of proof appearing one after another
  end       wordmark, URL, support line

Usage:
    python3 malihub-skill/motion_ad3.py job.json --out-dir out/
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
BRAND_DIM = (120, 78, 46)
INK = (14, 14, 18)
PANEL = (26, 26, 32)
STROKE = (56, 56, 66)
WHITE = (255, 255, 255)
MUTED = (168, 168, 180)
GREEN = (72, 199, 132)

BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"]
REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
       "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"]


def font(size, bold=True):
    for p in (BOLD if bold else REG):
        if Path(p).exists():
            return ImageFont.truetype(p, max(6, int(size)))
    return ImageFont.load_default()


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def spring(t, damp=0.62):
    """Overshoot then settle. 0 at t=0, about 1 at the end."""
    t = clamp(t)
    if t >= 1:
        return 1.0
    return 1 - math.exp(-6.2 * t) * math.cos(9.4 * t * damp * 2)


def lerp(a, b, t):
    return a + (b - a) * t


def rr(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrap(d, text, face, maxw):
    words, lines, cur = str(text).split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=face) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def bg_layer(accent=BRAND, glow_y=0.42, glow_r=0.55, dark=INK):
    img = Image.new("RGB", (W, H), dark)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(dark[0] + 10 * t), int(dark[1] + 8 * t),
                                       int(dark[2] + 12 * t)))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = W / 2, H * glow_y
    rr_ = W * glow_r
    gd.ellipse((cx - rr_, cy - rr_, cx + rr_, cy + rr_), fill=accent)
    glow = glow.filter(ImageFilter.GaussianBlur(210))
    return Image.blend(img, Image.blend(img, glow, 0.26), 0.65)


def grid_layer(alpha=26):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    step = 60
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, alpha))
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, alpha))
    return g.filter(ImageFilter.GaussianBlur(0.4))


# ---------------------------------------------------------------- scenes
def scene_title(job, s, t, dur, base):
    img = base.copy()
    d = ImageDraw.Draw(img)
    p = out_cubic(t / 0.45)
    lines = s.get("lines") or ["Flask", "at 1,299"]
    size = s.get("size", 190)
    y = H * 0.40 - (1 - p) * 70
    for i, ln in enumerate(lines):
        f = font(size, True)
        col = BRAND if i == len(lines) - 1 and s.get("accent_last", True) else WHITE
        a = out_cubic((t - i * 0.09) / 0.4)
        yy = y + i * int(size * 1.02)
        tw = d.textlength(ln, font=f)
        # slide + fade by drawing onto a layer
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text(((W - tw) / 2, yy + (1 - a) * 40), ln, font=f, fill=(*col, 255))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    d = ImageDraw.Draw(img)
    # accent underline draws in from the left
    up = out_cubic((t - 0.35) / 0.4)
    if up > 0.01 and s.get("underline", True):
        uy = y + len(lines) * int(size * 1.02) + 26
        uw = 300 * up
        d.rounded_rectangle((W / 2 - uw / 2, uy, W / 2 + uw / 2, uy + 14), radius=7, fill=BRAND)
    return img


def scene_listing(job, s, t, dur, base):
    img = base.copy()
    d = ImageDraw.Draw(img)
    cw, ch = 820, 1040
    cx, cy = (W - cw) / 2, (H - ch) / 2 - 40
    sp = spring(t / 0.55)
    # panel scale in
    sc = lerp(0.92, 1.0, sp)
    w2, h2 = cw * sc, ch * sc
    x0, y0 = cx + (cw - w2) / 2, cy + (ch - h2) / 2
    a = out_cubic(t / 0.3)

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((x0 + 8, y0 + 18, x0 + w2 + 8, y0 + h2 + 18), radius=54,
                         fill=(0, 0, 0, 190))
    lay = lay.filter(ImageFilter.GaussianBlur(30))
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((x0, y0, x0 + w2, y0 + h2), radius=48, fill=(*PANEL, 255),
                         outline=(*STROKE, 255), width=3)

    # photo area: the listing's own image, cover-cropped
    ph = h2 * 0.62
    photo = job.get("_photo")
    if photo is not None:
        pw = w2 - 56
        imgc = photo.copy()
        scl = max(pw / imgc.width, ph / imgc.height)
        imgc = imgc.resize((int(imgc.width * scl) + 1, int(imgc.height * scl) + 1), Image.LANCZOS)
        left = (imgc.width - pw) / 2
        top = (imgc.height - ph) / 2
        crop = imgc.crop((int(left), int(top), int(left + pw), int(top + ph)))
        m = Image.new("L", crop.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, crop.size[0] - 1, crop.size[1] - 1), radius=34, fill=255)
        lay.paste(crop.convert("RGBA"), (int(x0 + 28), int(y0 + 28)), m)

    # text rows reveal one after another
    rows = [
        (s.get("name") or "JP Flask", 58, WHITE, True),
        (s.get("sub") or "Black and white, brand new", 36, MUTED, False),
    ]
    ry = y0 + 28 + ph + 46
    for i, (txt, size, col, bold) in enumerate(rows):
        ra = out_cubic((t - 0.28 - i * 0.10) / 0.35)
        if ra <= 0:
            continue
        f = font(size, bold)
        for ln in wrap(ld, txt, f, w2 - 100):
            ld.text((x0 + 46, ry + (1 - ra) * 16), ln, font=f, fill=(*col, int(255 * ra)))
            ry += int(size * 1.28)

    # price pill and chip
    pa = spring((t - 0.62) / 0.45)
    if pa > 0:
        price = s.get("price") or "KES 1,299"
        pf = font(52, True)
        tw = ld.textlength(price, font=pf)
        pbox = (x0 + 46, ry + 26, x0 + 46 + tw + 72, ry + 26 + 96)
        psc = lerp(0.7, 1.0, pa)
        mx, my = (pbox[0] + pbox[2]) / 2, (pbox[1] + pbox[3]) / 2
        pb = (mx - (mx - pbox[0]) * psc, my - (my - pbox[1]) * psc,
              mx + (pbox[2] - mx) * psc, my + (pbox[3] - my) * psc)
        ld.rounded_rectangle(pb, radius=48, fill=(*BRAND, int(255 * clamp(pa))))
        ld.text((pbox[0] + 36, pbox[1] + 22), price, font=pf, fill=(*INK, int(255 * clamp(pa))))

    ca = out_cubic((t - 0.78) / 0.35)
    if ca > 0:
        chip = s.get("chip") or "Verified seller"
        cf = font(34, True)
        tx = x0 + 46 + (ld.textlength(s.get("price") or "KES 1,299", font=font(52, True)) + 96)
        ld.rounded_rectangle((tx, ry + 40, tx + ld.textlength(chip, font=cf) + 64, ry + 40 + 68),
                             radius=34, fill=(*GREEN, int(60 * ca)), outline=(*GREEN, int(200 * ca)), width=2)
        ld.text((tx + 32, ry + 56), chip, font=cf, fill=(*GREEN, int(255 * ca)))

    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    d = ImageDraw.Draw(img)
    cap = s.get("caption")
    if cap:
        f = font(50, True)
        for ln in wrap(d, cap, f, W - 160):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, H - 300), ln, font=f, fill=WHITE)
            break
    return img


def scene_phone(job, s, t, dur, base):
    img = base.copy()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pw, ph = 560, 1130
    px, py = (W - pw) / 2, (H - ph) / 2 - 70
    sp = spring(t / 0.55)
    sc = lerp(0.94, 1.0, sp)
    w2, h2 = pw * sc, ph * sc
    x0 = px + (pw - w2) / 2
    y0 = py + (ph - h2) / 2

    d.rounded_rectangle((x0 - 14, y0 - 14, x0 + w2 + 14, y0 + h2 + 14), radius=76,
                        fill=(38, 38, 46, 255), outline=(120, 120, 132, 255), width=4)

    frames = job.get("_phone_frames")
    if frames:
        idx = min(len(frames) - 1, int(t * FPS))
        shot = frames[idx]
        sw, sh = int(w2 - 30), int(h2 - 30)
        scl = max(sw / shot.width, sh / shot.height)
        shot = shot.resize((int(shot.width * scl) + 1, int(shot.height * scl) + 1), Image.LANCZOS)
        l2 = (shot.width - sw) / 2
        t2 = (shot.height - sh) / 2
        crop = shot.crop((int(l2), int(t2), int(l2 + sw), int(t2 + sh)))
        m = Image.new("L", crop.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, crop.size[0] - 1, crop.size[1] - 1), radius=62, fill=255)
        lay.paste(crop.convert("RGBA"), (int(x0 + 15), int(y0 + 15)), m)

    # notch
    d.rounded_rectangle((W / 2 - 62, y0 + 26, W / 2 + 62, y0 + 46), radius=10, fill=(0, 0, 0, 220))

    cap = s.get("caption")
    if cap:
        ca = out_cubic((t - 0.25) / 0.4)
        f = font(54, True)
        yy = y0 + h2 + 80
        for ln in wrap(d, cap, f, W - 200):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, yy + (1 - ca) * 18), ln, font=f, fill=(*WHITE, int(255 * ca)))
            yy += 70
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def scene_price(job, s, t, dur, base):
    img = base.copy()
    d = ImageDraw.Draw(img)
    price = s.get("price") or "KES 1,299"
    f = font(int(s.get("size", 210)), True)
    tw = d.textlength(price, font=f)
    sp = spring(t / 0.5)
    sc = lerp(0.55, 1.0, sp)
    cx, cy = W / 2, H * 0.46

    ring_a = out_cubic((t - 0.15) / 0.5)
    if ring_a > 0:
        rad = lerp(180, 400, ring_a)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((cx - rad, cy - rad * 0.55, cx + rad, cy + rad * 0.55),
                                    outline=(*BRAND, int(70 * ring_a)), width=10)
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        d = ImageDraw.Draw(img)

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.text((cx - tw * sc / 2, cy - 100 * sc), price, font=font(int(s.get("size", 210) * sc), True),
            fill=(*WHITE, 255))
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")

    d = ImageDraw.Draw(img)
    if s.get("sub"):
        sa = out_cubic((t - 0.45) / 0.4)
        sf = font(52, False)
        sub = s["sub"]
        tw2 = d.textlength(sub, font=sf)
        d.text(((W - tw2) / 2, cy + 190), sub, font=sf, fill=(*MUTED, int(255 * sa)))
    return img


def scene_confirm(job, s, t, dur, base):
    img = base.copy()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    pw, ph = 760, 620
    x0, y0 = (W - pw) / 2, (H - ph) / 2 - 60
    sp = spring(t / 0.5)
    sc = lerp(0.9, 1.0, sp)
    w2, h2 = pw * sc, ph * sc
    x0 += (pw - w2) / 2
    y0 += (ph - h2) / 2
    d.rounded_rectangle((x0, y0, x0 + w2, y0 + h2), radius=48, fill=(*PANEL, 255),
                        outline=(*STROKE, 255), width=3)

    # green tick draws itself
    tp = in_out((t - 0.15) / 0.45)
    cx, cy = W / 2, y0 + 170
    if tp > 0:
        d.ellipse((cx - 82, cy - 82, cx + 82, cy + 82), fill=(*GREEN, 42),
                  outline=(*GREEN, 220), width=5)
        pts = [(-38, 4), (-10, 32), (40, -30)]
        pts = [(cx + px, cy + py) for px, py in pts]
        n = max(1, int(3 * tp))
        seg = [pts[0], pts[1]][:n] if n <= 2 else pts
        if len(seg) >= 2:
            d.line(seg, fill=(*GREEN, 255), width=14, joint="curve")

    a1 = out_cubic((t - 0.45) / 0.35)
    if a1 > 0:
        f = font(70, True)
        txt = s.get("title") or "Payment confirmed"
        tw = d.textlength(txt, font=f)
        d.text(((W - tw) / 2, y0 + 300), txt, font=f, fill=(*WHITE, int(255 * a1)))

    rows = s.get("rows") or [["Item", "JP Flask"], ["Amount", "KES 1,299"], ["Seller", "Trendora Kenya"]]
    ry = y0 + 410
    for i, (k, v) in enumerate(rows):
        ra = out_cubic((t - 0.58 - i * 0.11) / 0.3)
        if ra <= 0:
            continue
        kf, vf = font(38, False), font(38, True)
        d.text((x0 + 60, ry + (1 - ra) * 12), str(k), font=kf, fill=(*MUTED, int(255 * ra)))
        tw = d.textlength(str(v), font=vf)
        d.text((x0 + w2 - 60 - tw, ry + (1 - ra) * 12), str(v), font=vf, fill=(*WHITE, int(255 * ra)))
        ry += 66
    img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
    return img


def scene_ticker(job, s, t, dur, base):
    img = base.copy()
    d = ImageDraw.Draw(img)
    items = s.get("items") or ["Brand new", "Verified seller", "Pay with M-Pesa"]
    y = H * 0.36
    for i, it in enumerate(items):
        a = out_cubic((t - 0.1 - i * 0.22) / 0.35)
        if a <= 0:
            continue
        f = font(64, True)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.ellipse((110, y + 16, 110 + 26, y + 42), fill=(*BRAND, int(255 * a)))
        ld.text((172, y - 6 + (1 - a) * 22), it, font=f, fill=(*WHITE, int(255 * a)))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        d = ImageDraw.Draw(img)
        y += 118
    if s.get("caption"):
        ca = out_cubic((t - 0.8) / 0.4)
        f = font(44, False)
        for ln in wrap(d, s["caption"], f, W - 200):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, H - 420), ln, font=f, fill=(*MUTED, int(255 * ca)))
    return img


def scene_end(job, s, t, dur, base):
    img = base.copy()
    d = ImageDraw.Draw(img)
    a = out_cubic(t / 0.4)
    y = H * 0.36
    for txt, size, col in (("malihub", 170, BRAND), ("kenya", 130, WHITE)):
        f = font(size, True)
        tw = d.textlength(txt, font=f)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text(((W - tw) / 2, y + (1 - a) * 26), txt, font=f, fill=(*col, 255))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        img = Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
        y += int(size * 1.1)
    d = ImageDraw.Draw(img)
    y += 60
    a2 = out_cubic((t - 0.25) / 0.4)
    url = s.get("url") or "malihubke.online"
    uf = font(58, True)
    tw = d.textlength(url, font=uf)
    d.text(((W - tw) / 2, y), url, font=uf, fill=(*WHITE, int(255 * a2)))
    y += 130
    a3 = out_cubic((t - 0.4) / 0.4)
    sub = s.get("sub") or "Verified sellers. Support +254795787261"
    sf = font(40, False)
    for ln in wrap(d, sub, sf, W - 180):
        tw2 = d.textlength(ln, font=sf)
        d.text(((W - tw2) / 2, y), ln, font=sf, fill=(*MUTED, int(255 * a3)))
        y += 54
    return img


RENDERERS = {
    "title": scene_title,
    "listing": scene_listing,
    "phone": scene_phone,
    "price": scene_price,
    "confirm": scene_confirm,
    "ticker": scene_ticker,
    "end": scene_end,
}

# a cut is a cut: hard transitions, one small slide on the type only
SLIDE_TYPES = {"title", "ticker", "end", "price", "confirm", "listing"}


def load_photo(path):
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        p = Path.cwd() / p
    if not p.exists():
        return None
    return Image.open(p).convert("RGB")


def load_phone_frames(job, s, dur):
    """Decode the beat's crop of the real capture at phone size, a few fps is enough."""
    src = job.get("source")
    if not src or not Path(src).exists():
        return None
    fpr = 30
    n = int(dur * fpr)
    fx, fy, fw, fh = s.get("focus", [0.06, 0.15, 0.88, 0.70])
    cx, cy = int(fx * 1080), int(fy * 1920)
    cw, ch = int(fw * 1080), int(fh * 1920)
    cy = max(0, min(1920 - ch, cy))
    cx = max(0, min(1080 - cw, cx))
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{float(s.get('in', 0)):.3f}",
           "-t", f"{dur:.3f}", "-i", src,
           "-vf", f"crop={cw}:{ch}:{cx}:{cy},scale=560:-1,fps={fpr}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    hgt = max(2, int(round(ch * 560 / cw / 2) * 2))
    size = 560 * hgt * 3
    frames = []
    for _ in range(n):
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        frames.append(Image.frombytes("RGB", (560, hgt), buf))
    p.stdout.close()
    p.kill()
    return frames or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--gain", type=float, default=0.26)
    ap.add_argument("--name", default="video.mp4")
    a = ap.parse_args()
    job = json.loads(a.job.read_text())
    a.out_dir.mkdir(parents=True, exist_ok=True)

    job["_photo"] = load_photo(job.get("photo"))
    scenes = job["scenes"]
    for s in scenes:
        if s.get("type") == "phone":
            s["_frames"] = load_phone_frames(job, s, float(s["duration"]))
            job["_phone_frames"] = s["_frames"]

    silent = a.out_dir / "silent.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", str(silent)],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    total_frames = 0
    for i, s in enumerate(scenes):
        stype = s.get("type") or "title"
        dur = float(s["duration"])
        n = int(round(dur * FPS))
        bg = bg_layer(s.get("accent_rgb") or BRAND,
                      float(s.get("glow_y", 0.42)),
                      float(s.get("glow_r", 0.55)))
        base = bg
        if s.get("grid"):
            base = Image.alpha_composite(bg.convert("RGBA"), grid_layer()).convert("RGB")
        fn = RENDERERS.get(stype, scene_title)
        for f in range(n):
            t = f / FPS
            img = fn(job, s, t, dur, base)
            enc.stdin.write(img.tobytes())
            total_frames += 1
        print(f"  scene {i+1}/{len(scenes)} {stype} {dur:.2f}s")

    enc.stdin.close()
    enc.wait()
    total = total_frames / FPS

    music = job.get("music")
    final = a.out_dir / a.name
    if music and Path(music).exists():
        fade_out = max(0.0, total - 1.8)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-stream_loop", "-1",
             "-i", music, "-filter_complex",
             f"[1:a]atrim=0:{total:.2f},asetpts=N/SR/TB,volume={a.gain},"
             f"afade=t=in:st=0:d=0.3,afade=t=out:st={fade_out:.2f}:d=1.3[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(final)], check=True)
        silent.unlink(missing_ok=True)
    else:
        silent.replace(final)
    print(f"OK {final} {total:.2f}s")


if __name__ == "__main__":
    main()
