#!/usr/bin/env python3
"""MaliHub FILM STRUCTURE: a locked stage film, the format of the @garv_fx SaaS reel.

The whole frame is a fixed comp: header, a 16:9 viewport, a six pill chapter bar
that scrubs in real time, a footer. Nothing on the stage moves for the whole
film. Only the picture inside the viewport changes, and it is pure drawn motion
graphics: no camera, no capture footage, no person, no voice.

Everything is drawn with Pillow frame by frame and piped into ffmpeg, reusing
motion_ad3.py's easing, spring, font and wrap helpers. The easing is the same
vocabulary as the other MaliHub renderers on purpose.

Usage:
    python3 malihub-skill/monitor_film.py job.json --out-dir output/.../jp-flask

Chapter types, in order: problem, promise, product, features, payoff, outro.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SKILL = Path(__file__).resolve().parent
sys.path.insert(0, str(SKILL))
from motion_ad3 import clamp, font, in_out, lerp, out_cubic, spring, wrap  # noqa: E402

# ------------------------------------------------------------------ stage
W, H = 1080, 1350
FPS = 30

INK = (11, 11, 15)
AMBER = (214, 138, 82)
AMBER_DEEP = (150, 92, 50)
WHITE = (255, 255, 255)
MUTED = (150, 150, 162)
FAINT = (96, 96, 108)
PANEL = (23, 23, 30)
PANEL2 = (31, 31, 39)
STROKE = (54, 54, 66)
GREEN = (72, 199, 132)
DARK_TEXT = (16, 12, 10)

HEAD_X = 68                      # 6.25 percent of the frame width
VW, VH = 944, 531                # exact 16:9, 87.4 percent of the width
VX = (W - VW) // 2               # 68
VY = 324                         # 24 percent down the frame
VR = 12                          # viewport corner radius
BAR_Y = 884                      # top edge of the chapter pills
BAR_H = 42
BAR_X = HEAD_X
BAR_W = VW
BAR_GAP = 8

# ------------------------------------------------------------------ helpers
def layer():
    return Image.new("RGBA", (VW, VH), (0, 0, 0, 0))


def comp(img, lay):
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def a(alpha, col):
    return (col[0], col[1], col[2], int(clamp(alpha) * 255))


def text_w(d, txt, f):
    return d.textlength(str(txt), font=f)


def tracked_w(d, txt, f, tracking):
    if not txt:
        return 0.0
    w = sum(d.textlength(c, font=f) for c in txt) + tracking * (len(txt) - 1)
    return w


def tracked(d, xy, txt, f, fill, tracking):
    """Letter spaced caps, as the header kicker and the pill labels use."""
    x, y = xy
    for c in txt:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + tracking


def rrect(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle((int(box[0]), int(box[1]), int(box[2]), int(box[3])),
                        radius=radius, fill=fill, outline=outline, width=width)


def card(d, box, radius=18, fill=PANEL, outline=STROKE, w=2, alpha=255):
    f = (fill[0], fill[1], fill[2], alpha) if fill else None
    o = (outline[0], outline[1], outline[2], alpha) if outline else None
    rrect(d, box, radius, f, o, w)


def inner_bg(glow=(0.5, 0.55), tint=AMBER, strength=0.30, seed=0.0):
    img = Image.new("RGB", (VW, VH), (9, 9, 13))
    d = ImageDraw.Draw(img)
    for y in range(VH):
        t = y / VH
        d.line([(0, y), (VW, y)], fill=(int(9 + 12 * t), int(9 + 9 * t), int(13 + 10 * t)))
    glow_img = Image.new("RGB", (VW, VH), (0, 0, 0))
    gd = ImageDraw.Draw(glow_img)
    cx, cy = VW * glow[0], VH * glow[1]
    r = VW * 0.55
    gd.ellipse((cx - r, cy - r * 0.9, cx + r, cy + r * 0.9),
               fill=(int(tint[0] * strength), int(tint[1] * strength), int(tint[2] * strength)))
    glow_img = glow_img.filter(ImageFilter.GaussianBlur(120))
    img = ImageChops.screen(img, glow_img)
    # a faint grid, so the empty stage still reads as a comp
    g = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for x in range(0, VW, 48):
        gd.line([(x, 0), (x, VH)], fill=(255, 255, 255, 7))
    for y in range(0, VH, 48):
        gd.line([(0, y), (VW, y)], fill=(255, 255, 255, 7))
    return comp(img, g)


def draw_line(img, y_mid, segs, size, t0, t, cx=VW / 2, gap=18, hl=AMBER,
              step=0.13, colour=WHITE):
    """One headline line built segment by segment; a highlight block snaps to fit."""
    f = font(size)
    asc, desc = f.getmetrics()
    lay = layer()
    d = ImageDraw.Draw(lay)
    widths = []
    for txt, hot in segs:
        widths.append(text_w(d, txt, f) + (26 if hot else 0))
    total = sum(widths) + gap * (len(segs) - 1)
    x = cx - total / 2
    for i, (txt, hot) in enumerate(segs):
        st = t - t0 - i * step
        vis = out_cubic(st / 0.32)
        if vis <= 0:
            x += widths[i] + gap
            continue
        dy = (1 - vis) * 24
        w = text_w(d, txt, f)
        if hot:
            sp = clamp(spring(st / 0.34))
            bw = max(4.0, (w + 26) * lerp(0.25, 1.0, sp))
            rrect(d, (x, y_mid - asc * 0.78 + dy, x + bw, y_mid + desc * 0.92 + dy),
                  10, a(vis * 1.3, hl))
            d.text((x + 13, y_mid - asc + dy), txt, font=f, fill=a(vis * 1.3, DARK_TEXT))
        else:
            d.text((x, y_mid - asc + dy), txt, font=f, fill=a(vis, colour))
        x += widths[i] + gap
    return comp(img, lay)


def fade_line(img, y, txt, size, t0, t, alpha_from=1.0, cx=VW / 2, colour=MUTED,
              bold=False, tracking=0.0, maxw=VW - 120):
    f = font(size, bold)
    lay = layer()
    d = ImageDraw.Draw(lay)
    av = out_cubic((t - t0) / 0.4) * alpha_from
    if av <= 0:
        return img
    lines = wrap(d, txt, f, maxw) if tracking <= 0 else [txt]
    yy = y
    for ln in lines:
        if tracking > 0:
            w = tracked_w(d, ln, f, tracking)
            tracked(d, (cx - w / 2, yy + (1 - av) * 16), ln, f, a(av, colour), tracking)
        else:
            w = text_w(d, ln, f)
            d.text((cx - w / 2, yy + (1 - av) * 16), ln, font=f, fill=a(av, colour))
        yy += int(size * 1.28)
    return comp(img, lay)


# ------------------------------------------------------------------ chapters
def ch_problem(ch, t, dur, img, job):
    """Cards swarm in, then the headline builds word by word."""
    lay = layer()
    d = ImageDraw.Draw(lay)
    cards = [
        (0.10, 46, 54, 336, "Sent KES 2,000", "seller went quiet"),
        (0.34, VW - 46 - 348, 34, 348, "No receipt", "nothing to prove it"),
        (0.58, 74, VH - 54 - 96, 350, "Is this seller real?", "no checks, no proof"),
        (0.82, VW - 74 - 340, VH - 44 - 96, 340, "Paid on WhatsApp", "it never arrived"),
    ]
    out = out_cubic((t - 1.55) / 0.5)
    for i, (t0, x, y, w, title, sub) in enumerate(cards):
        vin = out_cubic((t - t0) / 0.42)
        av = vin * (1 - out)
        if av <= 0:
            continue
        dx = (1 - vin) * (-60 if x < VW / 2 else 60)
        yy = y + (1 - vin) * 26
        card(d, (x + dx, yy, x + dx + w, yy + 84), 16, (*PANEL2, int(230 * av)),
             (*STROKE, int(210 * av)), 2)
        d.ellipse((x + dx + 20, yy + 24, x + dx + 34, yy + 38), fill=a(av * 0.9, AMBER))
        d.text((x + dx + 50, yy + 14), title, font=font(24), fill=a(av, WHITE))
        d.text((x + dx + 50, yy + 46), sub, font=font(20, False), fill=a(av * 0.9, MUTED))
    img = comp(img, lay)
    img = draw_line(img, 232, [("Too many", False), ("fakes.", True)], 62, 1.70, t)
    img = draw_line(img, 318, [("Too many", False), ("ghosts.", True)], 62, 1.96, t)
    img = fade_line(img, 398, "so you just stop buying.", 30, 2.95, t, colour=MUTED)
    return img


def ch_promise(ch, t, dur, img, job):
    img = draw_line(img, 190, [("Discover products", False)], 56, 0.10, t)
    img = draw_line(img, 268, [("on MaliHub", True)], 50, 0.34, t)
    # a check that draws itself under the line
    lay = layer()
    d = ImageDraw.Draw(lay)
    p = in_out((t - 0.85) / 0.45)
    if p > 0:
        cx, cy, r = VW / 2, 386, 34
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=a(0.14, GREEN), outline=a(0.9, GREEN), width=3)
        pts = [(cx - 13, cy + 1), (cx - 4, cy + 11), (cx + 14, cy - 11)]
        n = max(1, int(3 * p))
        seg = pts[:2] if n <= 2 else pts
        if len(seg) >= 2:
            d.line(seg, fill=a(1.0, GREEN), width=6, joint="curve")
    img = comp(img, lay)
    img = fade_line(img, 442, job["listing"].get("seller", ""), 26, 1.25, t, colour=MUTED)
    return img


def ch_product(ch, t, dur, img, job):
    """The drawn listing card: the listing's own photo, price, verified chip."""
    L = job.get("listing", {})
    photo = job.get("_photo")
    cw, chh = 690, 410
    x0 = (VW - cw) / 2
    y0 = (VH - chh) / 2 - 22
    sp = spring(t / 0.55)
    sc = lerp(0.93, 1.0, sp)
    w2, h2 = cw * sc, chh * sc
    bx = x0 + (cw - w2) / 2
    by = y0 + (chh - h2) / 2

    # shadow
    sl = layer()
    ImageDraw.Draw(sl).rounded_rectangle((bx + 6, by + 18, bx + w2 + 6, by + h2 + 18),
                                         radius=28, fill=(0, 0, 0, 200))
    img = comp(img, sl.filter(ImageFilter.GaussianBlur(26)))

    lay = layer()
    d = ImageDraw.Draw(lay)
    card(d, (bx, by, bx + w2, by + h2), 26, (*PANEL, 255), (*STROKE, 255), 2)

    # photo panel on the left of the card
    pw = w2 * 0.44
    inset = 18
    if photo is not None:
        ph = photo.copy()
        scl = max((pw - inset) / ph.width, (h2 - inset * 2) / ph.height)
        ph = ph.resize((int(ph.width * scl) + 1, int(ph.height * scl) + 1), Image.LANCZOS)
        l2 = (ph.width - (pw - inset * 2)) / 2
        t2 = (ph.height - (h2 - inset * 2)) / 2
        crop = ph.crop((int(l2), int(t2), int(l2 + pw - inset * 2), int(t2 + h2 - inset * 2)))
        m = Image.new("L", crop.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, crop.size[0] - 1, crop.size[1] - 1), radius=18, fill=255)
        lay.paste(crop.convert("RGBA"), (int(bx + inset), int(by + inset)), m)

    tx = bx + pw + 8
    tw = w2 - pw - 44
    ry = by + 34
    rows = [
        (L["name"], 40, WHITE, True),
        (L.get("sub", ""), 22, MUTED, False),
    ]
    for txt, size, col, bold in rows:
        av = out_cubic((t - 0.30) / 0.36)
        if av <= 0:
            continue
        f = font(size, bold)
        for ln in wrap(d, txt, f, tw):
            d.text((tx + (1 - av) * 14, ry), ln, font=f, fill=a(av, col))
            ry += int(size * 1.26)
        ry += 6

    # price pill
    pa = clamp(spring((t - 0.62) / 0.42))
    price = L["price"]
    pf = font(38)
    if pa > 0:
        pwid = text_w(d, price, pf) + 54
        rrect(d, (tx, ry + 4, tx + pwid * lerp(0.6, 1.0, pa), ry + 66), 31, a(pa, AMBER))
        d.text((tx + 27, ry + 16), price, font=pf, fill=a(pa, DARK_TEXT))

    # verified chip under the price
    ca = out_cubic((t - 0.86) / 0.36)
    if ca > 0 and L.get("chip"):
        cf = font(20)
        chip = L["chip"]
        cx2 = tx + 2
        cy2 = ry + 84
        cwid = tracked_w(d, chip.upper(), cf, 1.6) + 46
        rrect(d, (cx2, cy2, cx2 + cwid, cy2 + 38), 19, a(0.16 * ca, GREEN), a(0.85 * ca, GREEN), 2)
        d.ellipse((cx2 + 13, cy2 + 15, cx2 + 22, cy2 + 24), fill=a(ca, GREEN))
        tracked(d, (cx2 + 32, cy2 + 10), chip.upper(), cf, a(ca, GREEN), 1.6)

    # stock line
    sa = out_cubic((t - 1.05) / 0.36)
    if sa > 0:
        d.text((tx + 2, ry + 136), L.get("stock", ""), font=font(21, False),
               fill=a(sa, FAINT))
    img = comp(img, lay)
    img = fade_line(img, VH - 34, "the real listing, drawn", 19, 1.4, t, colour=FAINT,
                    tracking=2.4)
    return img


def ch_features(ch, t, dur, img, job):
    """Search, filters, M-Pesa checkout, oversized clipped type, stat tiles."""
    L = job.get("listing", {})
    t = t * 10 / dur
    cut1, cut2, cut3 = 2.55, 5.30, 7.75

    if t < cut1:
        lay = layer()
        d = ImageDraw.Draw(lay)
        # search bar with a query typed in
        bx, by, bw, bh = (VW - 720) / 2, 64, 720, 76
        sp = spring(t / 0.5)
        card(d, (bx, by, bx + bw, by + bh * sp), 38, (*PANEL, 255), (*STROKE, 255), 2)
        if sp > 0.6:
            d.ellipse((bx + 28, by + 30, bx + 44, by + 46), outline=a(0.8, MUTED), width=3)
            d.line([(bx + 42, by + 44), (bx + 50, by + 52)], fill=a(0.8, MUTED), width=3)
            q = L["name"][:40]
            n = int(clamp((t - 0.35) / 0.7) * len(q) + 0.0001)
            d.text((bx + 68, by + 22), q[:n], font=font(28), fill=a(1, WHITE))
            if int(t * 3) % 2 == 0 and t < 1.5:
                cw = text_w(d, q[:n], font(28))
                d.line([(bx + 70 + cw, by + 24), (bx + 70 + cw, by + 54)], fill=a(0.9, AMBER), width=3)

        # filter chips, "Home" switches on
        chips = ["All", "Home", "Electronics", "Fashion"]
        cx = (VW - 620) / 2
        for i, c in enumerate(chips):
            av = out_cubic((t - 0.7 - i * 0.09) / 0.3)
            if av <= 0:
                continue
            on = (c == "All" and t > 1.5)
            f = font(20)
            cwid = text_w(d, c, f) + 44
            fillc = a(0.92 * av, AMBER) if on else a(0.72 * av, PANEL2)
            rrect(d, (cx, 190, cx + cwid, 232), 21, fillc,
                  a(0.9 * av, AMBER) if on else a(0.9 * av, STROKE), 2)
            d.text((cx + 22, 200), c, font=f, fill=a(av, DARK_TEXT) if on else a(av, MUTED))
            cx += cwid + 12

        # a result row under the filters
        ra = out_cubic((t - 1.85) / 0.4)
        if ra > 0:
            rx, ry2 = (VW - 640) / 2, 282
            card(d, (rx, ry2 + (1 - ra) * 20, rx + 640, ry2 + 120 + (1 - ra) * 20), 16,
                 (*PANEL2, int(235 * ra)), (*STROKE, int(200 * ra)), 2)
            d.rounded_rectangle((rx + 14, ry2 + 14 + (1 - ra) * 20, rx + 110, ry2 + 106 + (1 - ra) * 20),
                                radius=12, fill=a(0.85 * ra, AMBER_DEEP))
            d.text((rx + 126, ry2 + 26 + (1 - ra) * 20), L["name"],
                   font=font(26), fill=a(ra, WHITE))
            d.text((rx + 126, ry2 + 66 + (1 - ra) * 20), L["price"],
                   font=font(22), fill=a(ra, AMBER))
            d.text((rx + 640 - 150, ry2 + 66 + (1 - ra) * 20), L.get("location", "")[:18], font=font(20, False),
                   fill=a(ra, MUTED))
        img = comp(img, lay)

    elif t < cut2:
        tt = t - cut1
        lay = layer()
        d = ImageDraw.Draw(lay)
        pw, ph = 660, 340
        px, py = (VW - pw) / 2, (VH - ph) / 2
        sp = spring(tt / 0.45)
        sc = lerp(0.93, 1.0, sp)
        w2, h2 = pw * sc, ph * sc
        px += (pw - w2) / 2
        py += (ph - h2) / 2
        card(d, (px, py, px + w2, py + h2), 24, (*PANEL, 255), (*STROKE, 255), 2)
        d.text((px + 34, py + 26), "Checkout", font=font(30), fill=a(1, WHITE))
        d.line([(px + 34, py + 74), (px + w2 - 34, py + 74)], fill=a(0.5, STROKE), width=2)
        rows = [("Item", L["name"]),
                ("Amount", L["price"]),
                ("Seller", L.get("seller", ""))]
        ry = py + 96
        for i, (k, v) in enumerate(rows):
            av = out_cubic((tt - 0.30 - i * 0.10) / 0.3)
            if av <= 0:
                continue
            d.text((px + 34, ry + (1 - av) * 10), k, font=font(21, False), fill=a(av, MUTED))
            vw = text_w(d, v, font(21))
            d.text((px + w2 - 34 - vw, ry + (1 - av) * 10), v, font=font(21), fill=a(av, WHITE))
            ry += 40
        # M-Pesa line
        ma = out_cubic((tt - 0.66) / 0.36)
        if ma > 0:
            rrect(d, (px + 34, ry + 10, px + 34 + 150, ry + 56), 12, a(ma, GREEN))
            d.text((px + 52, ry + 22), "M-PESA", font=font(22), fill=a(ma, (8, 40, 26)))
            d.text((px + 202, ry + 24), "pay from your phone", font=font(20, False), fill=a(ma, MUTED))
        # pay button with the amount
        ba = clamp(spring((tt - 0.82) / 0.4))
        if ba > 0:
            bwd = w2 - 68
            rrect(d, (px + 34, py + h2 - 66, px + 34 + bwd * lerp(0.5, 1.0, ba), py + h2 - 20),
                  23, a(ba, AMBER))
            lbl = "Pay " + (L["price"])
            lw = text_w(d, lbl, font(24))
            d.text((px + w2 / 2 - lw / 2, py + h2 - 56), lbl, font=font(24), fill=a(ba, DARK_TEXT))
        img = comp(img, lay)

    elif t < cut3:
        tt = t - cut2
        # oversized type clipped off the edge, the one time the type breaks the frame
        lay = layer()
        d = ImageDraw.Draw(lay)
        f = font(210)
        slide = lerp(140, 0, out_cubic(tt / 0.55))
        txt = "M-PESA"
        tw = text_w(d, txt, f)
        x = VW - tw * 0.78 - slide               # deliberately hangs off the right edge
        y = (VH - 210 * 0.95) / 2
        blk = layer()
        ImageDraw.Draw(blk).rectangle((x - 18, y + 26, VW + 20, y + 190),
                                      fill=a(0.95, AMBER))
        lay = Image.alpha_composite(lay, blk)
        d = ImageDraw.Draw(lay)
        d.text((x, y), txt, font=f, fill=a(1, WHITE))
        img = comp(img, lay)
        img = fade_line(img, 92, "checkout runs on M-Pesa", 24, 0.4, t, colour=MUTED)
        return img

    else:
        tt = t - cut3
        lay = layer()
        d = ImageDraw.Draw(lay)
        tiles = [("Browse", "marketplace listings"), ("M-Pesa", "checkout, Kenya ready"),
                 ("Real", "support when it matters")]
        tw3, gap = 268, 20
        total = tw3 * 3 + gap * 2
        x = (VW - total) / 2
        for i, (big, small) in enumerate(tiles):
            av = clamp(spring((tt - 0.10 - i * 0.14) / 0.45))
            if av <= 0:
                x += tw3 + gap
                continue
            yy = 150 + (1 - av) * 40
            card(d, (x, yy, x + tw3, yy + 210), 20, (*PANEL, int(255 * clamp(av))),
                 (*STROKE, int(255 * clamp(av))), 2)
            d.text((x + 24, yy + 40), big, font=font(38), fill=a(av, AMBER))
            for j, ln in enumerate(wrap(d, small, font(20), tw3 - 48)):
                d.text((x + 24, yy + 104 + j * 30), ln, font=font(20, False), fill=a(av, MUTED))
            x += tw3 + gap
        return comp(img, lay)
    return img


def ch_payoff(ch, t, dur, img, job):
    L = job.get("listing", {})
    price = L["price"]
    cx, cy = VW / 2, 196
    # ring
    ra = out_cubic((t - 0.10) / 0.5)
    if ra > 0:
        lay = layer()
        rad = lerp(120, 330, ra)
        ImageDraw.Draw(lay).ellipse((cx - rad, cy - rad * 0.62, cx + rad, cy + rad * 0.62),
                                    outline=a(0.32 * ra, AMBER), width=8)
        img = comp(img, lay)
    # the number slams in
    sp = spring(t / 0.5)
    f = font(int(118 * lerp(0.62, 1.0, sp)))
    lay = layer()
    d = ImageDraw.Draw(lay)
    tw = text_w(d, price, f)
    asc, desc = f.getmetrics()
    d.text((cx - tw / 2, cy - asc * 0.58), price, font=f, fill=a(clamp(t / 0.25), WHITE))
    img = comp(img, lay)
    # tick then the confirmed line
    tp = in_out((t - 1.15) / 0.4)
    lay = layer()
    d = ImageDraw.Draw(lay)
    if tp > 0:
        c2, r2 = (cx, 336), 26
        d.ellipse((c2[0] - r2, c2[1] - r2, c2[0] + r2, c2[1] + r2), fill=a(0.14, GREEN),
                  outline=a(0.9, GREEN), width=3)
        pts = [(c2[0] - 10, c2[1]), (c2[0] - 3, c2[1] + 8), (c2[0] + 11, c2[1] - 9)]
        seg = pts[:2] if tp < 0.66 else pts
        d.line(seg, fill=a(1, GREEN), width=5, joint="curve")
    img = comp(img, lay)
    img = fade_line(img, 384, "Explore this listing", 34, 1.45, t, colour=WHITE, bold=True)
    img = fade_line(img, 440, L.get("stock", ""), 22, 1.7, t, colour=MUTED)
    return img


def ch_outro(ch, t, dur, img, job):
    tf = job.get("title", {})
    av = out_cubic(t / 0.4)
    lay = layer()
    d = ImageDraw.Draw(lay)
    f1 = font(122)
    w1 = text_w(d, "malihub", f1)
    d.text(((VW - w1) / 2, 118 + (1 - av) * 24), "malihub", font=f1, fill=a(av, AMBER))
    f2 = font(86)
    w2 = text_w(d, "kenya", f2)
    av2 = out_cubic((t - 0.16) / 0.4)
    d.text(((VW - w2) / 2, 232), "kenya", font=f2, fill=a(av2, WHITE))
    img = comp(img, lay)
    # URL on a white plate
    pa = out_cubic((t - 0.42) / 0.4)
    if pa > 0:
        lay = layer()
        d = ImageDraw.Draw(lay)
        url = job.get("url_display") or "malihubke.online"
        uf = font(34)
        uw = text_w(d, url, uf)
        bw = uw + 76
        bx = (VW - bw) / 2
        by = 352 + (1 - pa) * 16
        rrect(d, (bx, by, bx + bw, by + 66), 33, a(pa, WHITE))
        d.text((bx + 38, by + 15), url, font=uf, fill=a(pa, (14, 14, 18)))
        img = comp(img, lay)
    img = fade_line(img, 452, "Explore more on MaliHub Kenya", 22, 0.72, t, colour=MUTED)
    return img


CHAPTERS = {
    "problem": ch_problem,
    "promise": ch_promise,
    "product": ch_product,
    "features": ch_features,
    "payoff": ch_payoff,
    "outro": ch_outro,
}


# ------------------------------------------------------------------ stage art
def stage_image(job):
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(11 + 9 * t), int(11 + 7 * t), int(15 + 9 * t)))
    # a very low amber bloom around the viewport, so the stage is not flat black
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((VX - 220, VY - 120, VX + VW + 220, VY + VH + 200), fill=(52, 33, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(150))
    img = ImageChops.screen(img, glow)

    d = ImageDraw.Draw(img)
    # header
    tracked(d, (HEAD_X, 72), "FILM STRUCTURE", font(20), AMBER, 6.2)
    f1 = font(88)
    d.text((HEAD_X - 4, 108), "malihub", font=f1, fill=WHITE)
    f2 = font(74)
    d.text((HEAD_X - 4, 208), job.get("title", {}).get("phrase", "beat by beat."), font=f2, fill=MUTED)
    # hairline + footer
    d.line([(HEAD_X, 1198), (W - HEAD_X, 1198)], fill=(255, 255, 255, 16), width=1)
    d.text((HEAD_X, 1244), job.get("handle", "@malihubke"), font=font(25, False), fill=MUTED)
    sf = font(25, False)
    sw = text_w(d, "Sound on", sf)
    d.text((W - HEAD_X - sw, 1244), "Sound on", font=sf, fill=MUTED)
    # speaker glyph
    sx = W - HEAD_X - sw - 26
    d.polygon([(sx, 1252), (sx + 7, 1252), (sx + 14, 1246), (sx + 14, 1268), (sx + 7, 1262), (sx, 1262)],
              fill=MUTED)
    for i, r in enumerate((6, 10)):
        d.arc((sx + 12 - r, 1257 - r, sx + 12 + r, 1257 + r), -55, 55, fill=MUTED, width=2)

    # viewport rim
    outer = (VX - 6, VY - 6, VX + VW + 6, VY + VH + 6)
    d.rounded_rectangle(outer, radius=VR + 6, outline=(70, 70, 82), width=2)
    d.rounded_rectangle((VX - 12, VY - 12, VX + VW + 12, VY + VH + 12), radius=VR + 12,
                        outline=(34, 34, 42), width=2)
    return img


def draw_bar(img, job, gt, total, chapters):
    """Six pills sized to their real durations, plus the live playhead."""
    d = ImageDraw.Draw(img)
    bars = [c["duration"] for c in chapters]
    usable = BAR_W - BAR_GAP * (len(bars) - 1)
    xs, x = [], BAR_X
    for du in bars:
        w = usable * du / sum(bars)
        xs.append((x, w))
        x += w + BAR_GAP

    # active chapter from the real clock
    acc, active = 0.0, 0
    for i, c in enumerate(chapters):
        if gt < acc + c["duration"]:
            active = i
            break
        acc += c["duration"]
        active = i

    for i, (c, (bx, bw)) in enumerate(zip(chapters, xs)):
        on = (i == active)
        f = font(13)
        lbl = c["name"].upper()
        fillc = AMBER if on else (34, 34, 42)
        rrect(d, (bx, BAR_Y, bx + bw - 1, BAR_Y + BAR_H), 8, fillc,
              None if on else (52, 52, 64), 1)
        tw = tracked_w(d, lbl, f, 1.5)
        tracked(d, (bx + bw / 2 - tw / 2, BAR_Y + 14), lbl, f,
                DARK_TEXT if on else FAINT, 1.5)

    # playhead
    px = BAR_X + clamp(gt / total) * BAR_W
    rrect(d, (px - 2, BAR_Y - 8, px + 2, BAR_Y + BAR_H + 8), 2, WHITE)
    d.ellipse((px - 5, BAR_Y - 15, px + 5, BAR_Y - 5), fill=WHITE)


# ------------------------------------------------------------------ render
def load_photo(path):
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        p = (Path.cwd() / p).resolve()
    if not p.exists():
        return None
    im = Image.open(p).convert("RGB")
    if max(im.size) > 1400:
        im.thumbnail((1400, 1400), Image.LANCZOS)
    return im


def validate_job(job):
    import re
    L = job.get("listing", {})
    if not isinstance(L.get("name"), str) or not L["name"].strip():
        raise ValueError("Listing name is required")
    if not re.fullmatch(r"KES (?:0|[1-9]\d{0,2}(?:,\d{3})*)", str(L.get("price", ""))):
        raise ValueError("Provide a verified price in KES with thousands separators")
    chapters = job.get("chapters", [])
    if [c.get("type") for c in chapters] != list(CHAPTERS):
        raise ValueError("Six chapters in the documented order are required")
    durations = [float(c["duration"]) for c in chapters]
    if any(not math.isfinite(d) or d < 2 for d in durations) or not 25 <= sum(durations) <= 35:
        raise ValueError("Chapters must be at least 2 seconds; total 25 to 35 seconds")
    if job.get("music") and not Path(job["music"]).is_file():
        raise ValueError("Configured music file is missing; omit music for silent audio")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("job", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--gain", type=float, default=0.28)
    ap.add_argument("--name", default="video.mp4")
    ap.add_argument("--fade", type=float, default=1.5)
    args = ap.parse_args()

    job = json.loads(args.job.read_text())
    args.out_dir.mkdir(parents=True, exist_ok=True)
    validate_job(job)
    job["_photo"] = load_photo(job.get("photo"))
    if job["_photo"] is None:
        raise ValueError("The real listing photo is required")

    chapters = job["chapters"]
    total = sum(float(c["duration"]) for c in chapters)
    stage = stage_image(job)
    bgs = {}
    for i, c in enumerate(chapters):
        bgs[i] = inner_bg(glow=(0.30 + 0.4 * ((i * 0.37) % 1.0), 0.55),
                          strength=0.26 if c.get("type") != "product" else 0.34)

    mask = Image.new("L", (VW, VH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, VW - 1, VH - 1), radius=VR, fill=255)

    silent = args.out_dir / "_silent.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", str(silent)],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    gt = 0.0
    frames = 0
    for i, c in enumerate(chapters):
        stype = c.get("type", "problem")
        fn = CHAPTERS.get(stype, ch_problem)
        dur = float(c["duration"])
        n = int(round(dur * FPS))
        print(f"  chapter {i + 1}/{len(chapters)} {stype:8s} {dur:5.2f}s  {n} frames")
        for k in range(n):
            t = k / FPS
            inner = fn(c, t, dur, bgs[i].copy(), job)
            frame = stage.copy()
            frame.paste(inner, (VX, VY), mask)
            draw_bar(frame, job, gt + t, total, chapters)
            enc.stdin.write(frame.tobytes())
            frames += 1
        gt += dur

    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("FFmpeg video encoding failed")
    real = frames / FPS

    music = job.get("music")
    final = args.out_dir / args.name
    if music and Path(music).exists():
        fade_st = max(0.0, real - args.fade)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-stream_loop", "-1", "-i", str(music),
             "-filter_complex",
             f"[1:a]atrim=0:{real:.3f},asetpts=N/SR/TB,volume={args.gain},"
             f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_st:.3f}:d={args.fade:.2f}[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(final)], check=True)
        silent.unlink(missing_ok=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(final)], check=True)
        silent.unlink()
    # Produce the promised review assets and platform-ready copy.
    cover_time = sum(float(c["duration"]) for c in chapters[:2]) + float(chapters[2]["duration"]) * 0.7
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(cover_time), "-i", str(final), "-frames:v", "1", str(args.out_dir / "cover.jpg")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(final), "-vf", f"fps=12/{real},scale=270:338,tile=4x3", "-frames:v", "1", str(args.out_dir / "contact_sheet.jpg")], check=True)
    L = job["listing"]
    caption = f'{L["name"]} | {L["price"]}\nExplore the listing on MaliHub Kenya.\n{job.get("listing_url", "https://www.malihubke.online")}\n'
    for platform in ("facebook", "x", "instagram", "tiktok"):
        (args.out_dir / f"{platform}.txt").write_text(caption, encoding="utf-8")
    print(f"OK {final} {real:.2f}s {W}x{H} {FPS}fps")


if __name__ == "__main__":
    main()
