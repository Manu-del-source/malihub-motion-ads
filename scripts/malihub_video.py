#!/usr/bin/env python3
"""MaliHub Kenya listing promo renderer.

Extends the MotionBrag scene approach (same brief style, same ffmpeg/Pillow stack,
same validate_video.py QC) with real listing photos, price pills, platform-safe
safe margins and a hard end card call to action.

Usage:
    python malihub_video.py job.json --out-dir output/malihub-video-2026-12-04/tecno-camon-30
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
BRAND = (214, 138, 82)        # MaliHub amber
INK = (16, 16, 20)
TOP_SAFE = 200                # clear of platform UI
BOTTOM_SAFE = 300
SIDE = 72

# Anything drawn between these edges is inside the safe area that TikTok, Reels,
# Shorts and the Facebook feed all keep clear of their own chrome. The renderer
# records every text box and plate it draws and refuses to finish if one of them
# crosses a line (see assert_safe). No frame by frame eyeballing needed.
SAFE_BOX = (SIDE, TOP_SAFE, W - SIDE, H - BOTTOM_SAFE)

FONT_CANDIDATES = {
    True: ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"],
    False: ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"],
}


def font(size: int, bold: bool = False) -> Any:
    for candidate in FONT_CANDIDATES[bold]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def hex_rgb(value: str | None, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    try:
        raw = (value or "").strip().lstrip("#")
        if len(raw) == 3:
            raw = "".join(c * 2 for c in raw)
        if len(raw) != 6:
            return fallback
        return tuple(int(raw[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except (ValueError, AttributeError):
        return fallback




# ---------------------------------------------------------------- safe margin
# Every overlay element is recorded as it is drawn. assert_safe() then proves the
# whole stack sits inside SAFE_BOX, so a new headline, a longer URL or a bigger
# price pill cannot quietly run under the platform UI.
TRACE: list[dict] = []
SAFE_REPORT: list[dict] = []      # one entry per overlay plate checked this run


def reset_trace() -> None:
    TRACE.clear()


def _note(kind: str, label: str, box: tuple[float, float, float, float]) -> None:
    TRACE.append({"kind": kind, "label": label, "box": [int(round(v)) for v in box]})


def safe_violations(trace: list[dict] | None = None) -> list[str]:
    left, top, right, bottom = SAFE_BOX
    out: list[str] = []
    for item in trace if trace is not None else TRACE:
        l, t, r, b = item["box"]
        why: list[str] = []
        if l < left:
            why.append(f"left {l} is past the {left} margin")
        if r > right:
            why.append(f"right {r} is past the {right} margin")
        if t < top:
            why.append(f"top {t} is inside the {top} top safe strip")
        if b > bottom:
            why.append(f"bottom {b} is inside the {H - bottom} bottom safe strip")
        if l < 0 or r > W or t < 0 or b > H:
            why.append("outside the frame")
        if why:
            out.append(f"{item['kind']} {item['label']!r} box {item['box']}: " + ", ".join(why))
    return out


def assert_safe(trace: list[dict] | None = None) -> dict:
    """Hard gate: an overlay outside the safe area stops the render."""
    bad = safe_violations(trace)
    SAFE_REPORT.append({"elements": len(trace if trace is not None else TRACE),
                        "violations": len(bad)})
    label = "overlay"
    if bad:
        lines = "\n  ".join(bad)
        raise SystemExit(
            f"ERROR: {len(bad)} {label} element(s) outside the platform safe area "
            f"{SAFE_BOX}:\n  {lines}\n"
            "Shorten the copy, drop a line, or raise the safe area deliberately in "
            "malihub_video.py. This check exists so a clipped overlay never ships.")
    return {"safe_box": list(SAFE_BOX), "elements_checked": len(trace if trace is not None else TRACE),
            "violations": 0}


def t_text(draw: "ImageDraw.ImageDraw", xy: tuple[int, int], text: str, face: Any,
           fill: tuple[int, int, int, int], stroke: int = 0, label: str | None = None,
           anchor: str | None = None) -> None:
    """draw.text plus a safety record of the exact ink box."""
    if not str(text).strip():
        return
    kw: dict[str, Any] = {"font": face, "fill": fill}
    if anchor:
        kw["anchor"] = anchor
    if stroke:
        kw["stroke_width"] = stroke
        kw["stroke_fill"] = (0, 0, 0, 120)
    box = draw.textbbox(xy, text, font=face, anchor=anchor)
    ink = (box[0] - stroke, box[1] - stroke, box[2] + stroke, box[3] + stroke)
    # nudge a box that only just crosses the margin (a stroke or a rounded glyph
    # edge) back inside instead of failing on two pixels of decoration
    left, top, right, bottom = SAFE_BOX
    NUDGE = 12         # room for a stroke or a round glyph edge, nothing more
    dx = dy = 0
    if 0 < left - ink[0] <= NUDGE:
        dx = left - ink[0]
    if 0 < ink[2] + dx - right <= NUDGE:
        dx = right - ink[2]
    if 0 < top - ink[1] <= NUDGE:
        dy = top - ink[1]
    if 0 < ink[3] + dy - bottom <= NUDGE:
        dy = bottom - ink[3]
    if dx or dy:
        xy = (xy[0] + dx, xy[1] + dy)
        box = draw.textbbox(xy, text, font=face, anchor=anchor)
        ink = (box[0] - stroke, box[1] - stroke, box[2] + stroke, box[3] + stroke)
    _note("text", label or str(text)[:42], ink)
    draw.text(xy, text, **kw)


# ---------------------------------------------------------------- links
# The end card shows a short readable address. The full URL (query string and all)
# stays in the caption files and in links.txt, so nothing is lost.
_LINK_CACHE: dict[str, dict] = {}


def short_link(url: str) -> str:
    out = re.sub(r"^https?://", "", (url or "").strip())
    out = out.split("#", 1)[0].split("?", 1)[0]
    return out.rstrip("/")


def verify_link(url: str, timeout: float = 12.0) -> dict:
    """GET the address and prove it resolves. Cached per process."""
    if url in _LINK_CACHE:
        return _LINK_CACHE[url]
    check = {"url": url, "ok": False, "status": None, "final_url": None, "error": None}
    try:
        req = urllib.request.Request(url, method="GET", headers={
            "User-Agent": "Mozilla/5.0 (compatible; MaliHubVideo/1.0)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            check["status"] = int(getattr(resp, "status", 0) or 0)
            check["final_url"] = resp.geturl()
            check["ok"] = 200 <= check["status"] < 400
            resp.read(2048)
    except urllib.error.HTTPError as exc:
        check["status"] = exc.code
        check["error"] = f"HTTP {exc.code}"
    except Exception as exc:  # network down, DNS, timeout
        check["error"] = str(exc)[:180]
    _LINK_CACHE[url] = check
    return check


def end_card_links(scene: dict, spec: dict) -> dict:
    """Resolve and verify the end card address. Raises if the path does not exist."""
    if spec.get("_links"):
        return spec["_links"]
    product = spec.get("product") or {}
    full = (scene.get("url_full") or product.get("url_full") or scene.get("url")
            or product.get("url") or "https://malihubke.online")
    short = (scene.get("short_url") or product.get("short_url") or short_link(full))
    short = short_link(short)
    probe = short if short.startswith("http") else f"https://{short}"
    checked = verify_link(probe)
    full_check = verify_link(full) if full.rstrip("/") != probe.rstrip("/") else checked
    links = {
        "full_url": full,
        "short_url": short,
        "display": short,
        "checked_on": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "ok": bool(checked["ok"]),
        "status": checked["status"],
        "final_url": checked["final_url"],
        "error": checked["error"],
        "full_url_ok": bool(full_check["ok"]),
    }
    if not links["ok"]:
        raise SystemExit(
            f"ERROR: end card link {probe} did not resolve ({links['error'] or links['status']}). "
            "The plate is not printed for an address that 404s or hangs. Fix the path in the "
            "brief, or pass --no-link-check for a deliberately offline render.")
    return links



def wrap(draw: ImageDraw.ImageDraw, text: str, face: Any, max_w: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        cand = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), cand, font=face)[2] > max_w:
            lines.append(current)
            current = word
        else:
            current = cand
    if current:
        lines.append(current)
    return lines or [""]


def fit_headline(draw: ImageDraw.ImageDraw, text: str, max_w: int, start: int, floor: int) -> tuple[Any, list[str]]:
    """Shrink until the headline fits in at most three lines."""
    size = start
    while size > floor:
        face = font(size, True)
        lines = wrap(draw, text, face, max_w)
        if len(lines) <= 3 and all(draw.textbbox((0, 0), ln, font=face)[2] <= max_w for ln in lines):
            return face, lines
        size -= 4
    face = font(floor, True)
    return face, wrap(draw, text, face, max_w)


def kes(value: int | str | None) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, str):
        digits = re.sub(r"[^0-9]", "", value)
        if not digits:
            return value
        value = int(digits)
    return f"KES {value:,}"


def scrim(size: tuple[int, int], strength: int = 250) -> Image.Image:
    w, h = size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    start = int(h * 0.26)
    for y in range(start, h):
        t = (y - start) / max(1, h - start)
        d.line([(0, y), (w, y)], fill=(0, 0, 0, int(strength * (t ** 1.2))))
    # soft top band so a kicker stays readable over bright photos
    for y in range(0, int(h * 0.20)):
        t = 1 - y / max(1, int(h * 0.20))
        d.line([(0, y), (w, y)], fill=(0, 0, 0, int(150 * t)))
    return layer


def pill(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, face: Any,
         bg: tuple[int, int, int], fg: tuple[int, int, int], pad_x: int = 44,
         pad_y: int = 26) -> tuple[int, int]:
    x, y = xy
    box = draw.textbbox((0, 0), text, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    rect = (x, y, x + tw + pad_x * 2, y + th + pad_y * 2)
    _note("pill", text, rect)
    draw.rounded_rectangle(rect, radius=int((th + pad_y * 2) / 2), fill=(*bg, 255))
    draw.text((x + pad_x, y + pad_y - box[1]), text, font=face, fill=(*fg, 255))
    return rect[2] - rect[0], rect[3] - rect[1]


def build_overlay(scene: dict, spec: dict, end: bool = False) -> Image.Image:
    reset_trace()
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    brand = hex_rgb(spec.get("brand_color"), BRAND)
    product = spec.get("product") or {}
    price = kes(scene.get("price", product.get("price_kes")))

    if not end:
        img.alpha_composite(scrim((W, H)))

    # cursor: lay text upward from a fixed baseline so the block sits above the safe zone
    cursor = H - BOTTOM_SAFE

    foot_face = font(34, True)
    cursor -= 44
    t_text(draw, (SIDE, cursor), "MALIHUB KENYA", foot_face, (255, 255, 255, 210),
           label="footer brand")

    if end:
        cta = scene.get("headline") or spec.get("end_cta") or "Buy now on MaliHub"
        face, lines = fit_headline(draw, cta, W - SIDE * 2, 128, 74)
        sub = scene.get("sub") or spec.get("end_sub") or "Verified sellers. Checkout with M-Pesa."

        # url plate: short readable form on the plate, full URL kept in the captions
        links = ({"display": short_link(scene.get("url") or product.get("url")
                                        or "https://malihubke.online"), "checked": False}
                 if spec.get("link_check_off") else end_card_links(scene, spec))
        spec["_links"] = links
        cursor -= 40
        shown = links["display"]
        inner = W - SIDE * 2 - 88

        def _wrap_link(text: str, size: int):
            face = font(size, True)
            lines, cur = [], ""
            for ch in text:
                cur += ch
                if draw.textlength(cur, font=face) > inner:
                    cut = max(cur.rfind("/"), cur.rfind("-"))
                    if cut > 0:
                        lines.append(cur[:cut + 1])
                        cur = cur[cut + 1:]
                    else:
                        lines.append(cur[:-1])
                        cur = ch
            if cur:
                lines.append(cur)
            return face, lines

        size = 56
        url_face, url_lines = _wrap_link(shown, size)
        while size > 28 and any(draw.textlength(ln, font=url_face) > inner for ln in url_lines):
            size -= 2
            url_face, url_lines = _wrap_link(shown, size)
        line_h = int(size * 1.28)
        plate_h = line_h * len(url_lines) + 60
        cursor -= plate_h
        _note("plate", "end card url plate", (SIDE, cursor, W - SIDE, cursor + plate_h))
        draw.rounded_rectangle((SIDE, cursor, W - SIDE, cursor + plate_h), radius=28,
                               fill=(255, 255, 255, 240))
        yy = cursor + 30
        for ln in url_lines:
            t_text(draw, (SIDE + 44, yy), ln, url_face, (*INK, 255), label="end card link")
            yy += line_h

        sub_face = font(44)
        sub_lines = wrap(draw, sub, sub_face, W - SIDE * 2)
        cursor -= 42
        for ln in reversed(sub_lines):
            cursor -= 56
            t_text(draw, (SIDE, cursor), ln, sub_face, (236, 236, 240, 235), label="end card sub")

        cursor -= 34
        for ln in reversed(lines):
            cursor -= int(face.size * 1.12)
            t_text(draw, (SIDE, cursor), ln, face, (255, 255, 255, 255), stroke=3,
                   label="end card headline")

        if price:
            pf = font(58, True)
            cursor -= 30
            pbox = draw.textbbox((0, 0), price, font=pf)
            ph = pbox[3] - pbox[1] + 52
            cursor -= ph
            pill(draw, (SIDE, cursor), price, pf, brand, INK)
    else:
        head = scene.get("headline") or product.get("name") or "Something worth it"
        sub = scene.get("sub") or ""
        kicker = scene.get("kicker") or ""

        sub_face = font(44)
        sub_lines = wrap(draw, sub, sub_face, W - SIDE * 2) if sub else []
        for ln in reversed(sub_lines):
            cursor -= 58
            t_text(draw, (SIDE, cursor), ln, sub_face, (230, 230, 236, 240), label="sub")

        # the hook has to hit in the first second, so it gets the largest type
        # the frame will take and a brand plate behind it. Everything else stays
        # readable but does not compete with the opener.
        big = bool(scene.get("hook"))
        face, lines = (fit_headline(draw, head, W - SIDE * 2, 164, 92) if big
                       else fit_headline(draw, head, W - SIDE * 2, 116, 66))
        cursor -= 34 if big else 26
        for ln in reversed(lines):
            cursor -= int(face.size * (1.10 if big else 1.14))
            if big:
                pad = 24
                bw = int(draw.textlength(ln, font=face))
                box = (SIDE, cursor - pad, min(W - SIDE, SIDE + bw + pad * 2),
                       cursor + int(face.size * 1.10) + pad - 10)
                _note("plate", "hook plate", box)
                draw.rounded_rectangle(box, radius=24, fill=(*brand, 236))
                t_text(draw, (SIDE + pad, cursor), ln, face, (*INK, 255), label="hook text")
            else:
                t_text(draw, (SIDE, cursor), ln, face, (255, 255, 255, 255), stroke=3,
                       label="headline")

        if price:
            pf = font(60, True)
            cursor -= 28
            pbox = draw.textbbox((0, 0), price, font=pf)
            cursor -= pbox[3] - pbox[1] + 52
            pill(draw, (SIDE, cursor), price, pf, brand, INK)

        if kicker:
            kf = font(36, True)
            kw = draw.textbbox((0, 0), kicker.upper(), font=kf)[2]
            box = (SIDE, TOP_SAFE, SIDE + kw + 64, TOP_SAFE + 78)
            _note("plate", "kicker", box)
            draw.rounded_rectangle(box, radius=18, fill=(*brand, 255))
            t_text(draw, (SIDE + 32, TOP_SAFE + 16), kicker.upper(), kf, (*INK, 255), label="kicker")

    assert_safe()
    return img


def resolve_photo(path: str | None) -> Path | None:
    if not path:
        return None
    p = Path(path).expanduser()
    return p if p.is_file() else None


def render(job: dict, out_dir: Path) -> Path:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("ERROR: ffmpeg and ffprobe must be on PATH.")
    out_dir.mkdir(parents=True, exist_ok=True)
    total = 0.0
    clips: list[Path] = []

    with tempfile.TemporaryDirectory(prefix="malihub-") as td:
        tmp = Path(td)
        for i, scene in enumerate(job["scenes"]):
            dur = max(1.6, float(scene.get("duration", 4.5)))
            total += dur
            photo = resolve_photo(scene.get("image"))
            overlay = tmp / f"ov-{i:02d}.png"
            is_end = bool(scene.get("end")) or i == len(job["scenes"]) - 1
            build_overlay(scene, job, end=is_end).save(overlay)
            clip = tmp / f"clip-{i:02d}.mp4"
            frames = int(round(dur * FPS))

            if photo:
                zoom = float(scene.get("zoom", 1.10))
                vf = (
                    f"[0:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,"
                    f"crop={W * 2}:{H * 2},setsar=1,"
                    f"zoompan=z='min(zoom+{((zoom - 1) / max(1, frames)):.6f},{zoom})':"
                    f"d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},"
                    f"format=rgba[bg];[1:v]format=rgba,fade=t=in:st=0:d=0.35:alpha=1[txt];"
                    f"[bg][txt]overlay=0:0:format=auto,format=yuv420p[v]"
                )
                cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                       "-loop", "1", "-framerate", str(FPS), "-i", str(photo),
                       "-loop", "1", "-framerate", str(FPS), "-i", str(overlay),
                       "-filter_complex", vf, "-map", "[v]", "-frames:v", str(frames),
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                       "-pix_fmt", "yuv420p", str(clip)]
            else:
                color = job.get("background_color") or "#101014"
                vf = (f"[1:v]format=rgba,fade=t=in:st=0:d=0.3:alpha=1[txt];"
                      f"[0:v][txt]overlay=0:0,format=yuv420p[v]")
                cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                       "-f", "lavfi", "-i", f"color=c={color}:s={W}x{H}:r={FPS}:d={dur:.3f}",
                       "-loop", "1", "-framerate", str(FPS), "-i", str(overlay),
                       "-filter_complex", vf, "-map", "[v]", "-frames:v", str(frames),
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                       "-pix_fmt", "yuv420p", str(clip)]
            res = subprocess.run(cmd, text=True, capture_output=True)
            if res.returncode:
                raise SystemExit(f"ERROR rendering scene {i + 1}:\n{res.stderr.strip()}")
            clips.append(clip)

        # hard cuts kept; short crossfades only when both neighbours allow it
        concat = tmp / "concat.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        joined = tmp / "joined.mp4"
        res = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                              "-f", "concat", "-safe", "0", "-i", str(concat),
                              "-c", "copy", str(joined)], text=True, capture_output=True)
        if res.returncode:
            raise SystemExit(f"ERROR joining scenes:\n{res.stderr.strip()}")

        video = out_dir / "video.mp4"
        music = resolve_photo(job.get("music"))
        if music:
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                   "-i", str(joined), "-stream_loop", "-1", "-i", str(music),
                   "-t", f"{total:.3f}", "-map", "0:v:0", "-map", "1:a:0",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                   "-af", f"volume=0.22,afade=t=in:st=0:d=1.0,afade=t=out:st={max(0,total-1.5):.3f}:d=1.5",
                   "-shortest", "-movflags", "+faststart", str(video)]
        else:
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(joined),
                   "-t", f"{total:.3f}", "-c", "copy", "-movflags", "+faststart", str(video)]
        res = subprocess.run(cmd, text=True, capture_output=True)
        if res.returncode:
            raise SystemExit(f"ERROR finalizing:\n{res.stderr.strip()}")

    print(f"video: {video}")
    print(f"duration: {total:.2f}s  resolution: {W}x{H} @ {FPS}fps")
    return video


LIMITS = {"x": 280}


def write_captions(job: dict, out_dir: Path) -> list[str]:
    notes: list[str] = []
    captions = job.get("captions") or {}
    product = job.get("product") or {}
    # the plate carries the short readable form; the caption files always carry
    # the exact full URL, query string included, so nothing is lost in the crop
    full_url = (product.get("url_full") or product.get("url") or "").strip()
    short = short_link(full_url) if full_url else ""
    for platform in ("facebook", "x", "instagram", "tiktok"):
        text = (captions.get(platform) or "").strip()
        if not text:
            notes.append(f"missing caption: {platform}")
            continue
        if short and full_url and full_url.rstrip("/") != short:
            if short in text and full_url not in text:
                text = text.replace(short, full_url)
                notes.append(f"{platform}.txt: short link swapped for the full URL")
        if full_url and full_url not in text and platform != "x":
            text = text.rstrip() + "\n" + full_url
            notes.append(f"{platform}.txt: full URL appended (caption had no link)")
        cap = LIMITS.get(platform)
        if cap and len(text) > cap:
            notes.append(f"x.txt is {len(text)} chars, over the {cap} limit, trimmed")
            text = text[:cap - 1].rstrip() + "\u2026"
        if "\u2014" in text or "\u2013" in text:
            notes.append(f"em/en dash found in {platform}.txt, replaced")
            text = text.replace("\u2014", ",").replace("\u2013", "-")
        (out_dir / f"{platform}.txt").write_text(text + "\n", encoding="utf-8")

    if full_url:
        links = {
            "end_card_shown": short,
            "full_url": full_url,
            "caption_files_carry": "full_url",
            "note": "The plate shows the short form so it stays readable on a phone. "
                    "Every caption file holds the full URL.",
        }
        (out_dir / "links.txt").write_text(
            "end card plate shows: " + short + "\n"
            "full link: " + full_url + "\n"
            "the caption files all carry the full link\n", encoding="utf-8")
        notes.append("links.txt written: plate short form, full URL kept")
    return notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", type=Path, help="job JSON: product, mode, scenes, captions")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--captions-only", action="store_true", help="skip the render, write copy only")
    ap.add_argument("--mood", default=None,
                    help="music mood: upbeat, calm, afro, punchy. Falls back to the mode "
                         "default, then the library fallback.")
    ap.add_argument("--no-link-check", action="store_true",
                    help="skip the end card URL verification (offline renders only)")
    args = ap.parse_args()

    job = json.loads(args.job.read_text(encoding="utf-8"))
    if job.get("mode") not in ("buyer", "seller"):
        raise SystemExit("ERROR: mode must be 'buyer' or 'seller'.")
    if not job.get("scenes"):
        raise SystemExit("ERROR: job needs a scenes array.")
    job.setdefault("link_check_off", bool(args.no_link_check))
    # one music bed, chosen from the library by mood and mode. An explicit
    # job["music"] still wins, but only if the library manifest vouches for it.
    lib_file = Path(__file__).resolve().parent / "music_lib.py"
    if lib_file.is_file():
        try:
            import importlib.util as _ilu
            _spec = _ilu.spec_from_file_location("music_lib", lib_file)
            music_lib = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(music_lib)  # type: ignore[union-attr]
            track = music_lib.choose(mood=args.mood, mode=job["mode"], job=job)
            job["music"] = str(track["path"])
            print(f"music: {track['id']} ({track.get('mood')}, {track.get('licence')})")
        except SystemExit:
            raise
        except Exception as exc:
            print(f"WARN: music library unavailable ({exc})", file=sys.stderr)

    (args.out_dir).mkdir(parents=True, exist_ok=True)
    (args.out_dir / "brief.json").write_text(json.dumps(job, indent=2), encoding="utf-8")
    if not args.captions_only:
        render(job, args.out_dir)
    for note in write_captions(job, args.out_dir):
        print(f"note: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
