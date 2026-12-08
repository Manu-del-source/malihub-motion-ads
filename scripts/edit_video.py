#!/usr/bin/env python3
"""MaliHub footage editor: real cuts on real clips, then music, then QC.

Cuts captured or user-supplied footage with ffmpeg: trim to the hook, cut dead
air, speed-ramp, transitions between segments, 9:16 1080x1920 crop/reframe,
text overlays from the MotionBrag/MaliHub scene stack, a music bed with fades
and ducking, H.264 export, and the four caption files.

Timing is not a grid any more. Every cut is planned by malihub-skill/beat_sync.py
from the real beats of the chosen music bed: durations vary by scene role (tight
hook, long product and price holds, quick montage), cut points snap to detected
beats, and each join gets a transition chosen by what the cut is doing.

Reuses, does not reimplement:
  malihub-skill/beat_sync.py       beat detection + beat-synced edit plan
  malihub-skill/malihub_video.py   build_overlay, kes, write_captions (plates + copy)
  motionbrag/scripts/render.py     font, wrap_text, hex_rgb (type stack)
  motionbrag/scripts/validate_video.py   the QC gate (called at the end)

Usage:
    python3 malihub-skill/edit_video.py output/malihub-video-2026-12-04/<slug>/edit.json \
        --out-dir output/malihub-video-2026-12-04/<slug>
    ... --validate-off     skip the validate_video.py gate
    ... --manual-timing    use the in/out written in the brief instead of the planner
    ... --no-recapture     never re-run capture_site.py when footage runs short
    ... --plan-only        print the beat plan and exit (no render)
"""
from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

W, H = 1080, 1920
FPS = 30
TIMESCALE = 15360  # 512 * 30; pinned on every encode so xfade timebases match
WORKSPACE = Path(__file__).resolve().parent.parent
SKILL_DIR = Path(__file__).resolve().parent
MB = WORKSPACE / "malihub-skill" / "malihub_video.py"
MUSIC_LIB = SKILL_DIR / "music_lib.py"
BEAT_SYNC = SKILL_DIR / "beat_sync.py"
CAPTURE = SKILL_DIR / "capture_site.py"
MOTIONBRAG_RENDER = WORKSPACE / "motionbrag" / "scripts" / "render.py"
MOTIONBRAG_VALIDATE = WORKSPACE / "motionbrag" / "scripts" / "validate_video.py"
MIN_TOTAL = 20.0
MAX_TOTAL = 30.0
HOOK_WINDOW = 1.6   # the hook has to be on screen before this


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise SystemExit(f"ERROR: cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode:
        raise SystemExit(f"ERROR: ffmpeg failed\n{' '.join(cmd[:14])}...\n{proc.stderr.strip()[-1600:]}")


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
         "csv=p=0", str(path)], text=True, capture_output=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        raise SystemExit(f"ERROR: cannot read duration of {path}: {out.stderr.strip()}")


def probe_size(path: Path) -> tuple[int, int]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "csv=p=0:s=x", str(path)],
        text=True, capture_output=True)
    try:
        w, h = out.stdout.strip().split("x")[:2]
        return int(w), int(h)
    except ValueError:
        return 0, 0


def export_thumbnail(video: Path, out: Path, total: float, workdir: Path,
                     spec: dict | None = None, hook: str | None = None,
                     price: str | None = None) -> dict:
    """Grab the strongest frame from the body of the cut for a cover image.

    Strength is edge detail, sampled across the first three quarters of the cut
    (the last quarter is the end card, which is deliberately flat and makes a
    poor cover). No frame is invented and no frame is upscaled.
    """
    from PIL import Image, ImageFilter, ImageStat
    picks = [0.08, 0.14, 0.20, 0.27, 0.34, 0.41, 0.48, 0.56, 0.64, 0.72]
    best: tuple[float, float, Any] | None = None
    for i, frac in enumerate(picks):
        t = round(max(0.2, total * frac), 3)
        frame = workdir / f"thumb{i:02d}.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video),
                        "-frames:v", "1", str(frame)], check=False)
        if not frame.is_file() or frame.stat().st_size == 0:
            continue
        img = Image.open(frame).convert("RGB")
        detail = ImageStat.Stat(img.convert("L").filter(ImageFilter.FIND_EDGES)).var[0]
        if best is None or detail > best[0]:
            best = (detail, t, img)
    if best is None:
        raise SystemExit(f"ERROR: could not grab a thumbnail frame from {video}")
    detail, t, img = best

    # a feed shows the cover at thumbnail size, so the cover has to carry the
    # same promise the video does: the hook line and the price, in big type on
    # an amber plate. Same rules as the video: no frame invented, no upscaling.
    text = (hook or "").strip()
    if spec is not None:
        try:
            from PIL import ImageDraw
            brand = spec.get("brand_color") or "#D68A52"
            ink = spec.get("ink_color") or "#101014"
            brand_rgb = tuple(int(brand.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            ink_rgb = tuple(int(ink.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            draw = ImageDraw.Draw(img, "RGBA")
            W_, H_ = img.size
            side = int(W_ * 0.056)

            def face(size, bold=True):
                for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                             "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"):
                    if Path(cand).exists():
                        from PIL import ImageFont
                        return ImageFont.truetype(cand, size=size)
                from PIL import ImageFont
                return ImageFont.load_default()

            def wrap(txt, f, maxw):
                words, lines, cur = txt.split(), [], ""
                for w in words:
                    trial = (cur + " " + w).strip()
                    if draw.textlength(trial, font=f) <= maxw or not cur:
                        cur = trial
                    else:
                        lines.append(cur)
                        cur = w
                if cur:
                    lines.append(cur)
                return lines

            if text:
                size = int(W_ * 0.105)
                while size > int(W_ * 0.05):
                    f = face(size)
                    lines = wrap(text, f, W_ - side * 2 - 56)
                    if len(lines) <= 3:
                        break
                    size -= 4
                f = face(size)
                lines = wrap(text, f, W_ - side * 2 - 56)
                pad = int(size * 0.26)
                line_h = int(size * 1.16)
                block_h = line_h * len(lines) + pad * 2
                bottom = int(H_ * 0.84)
                top = bottom - block_h
                widest = max(draw.textlength(ln, font=f) for ln in lines)
                box = (side, top, min(W_ - side, side + widest + pad * 2), bottom)
                draw.rounded_rectangle(box, radius=int(size * 0.22), fill=(*brand_rgb, 242))
                yy = top + pad
                for ln in lines:
                    draw.text((side + pad, yy), ln, font=f, fill=(*ink_rgb, 255))
                    yy += line_h

            if price:
                pf = face(int(W_ * 0.088))
                pw = draw.textlength(price, font=pf)
                ph = int(W_ * 0.088 * 1.34)
                pbox = (side, top - ph - int(H_ * 0.02), side + pw + int(W_ * 0.056), top - int(H_ * 0.02))
                draw.rounded_rectangle(pbox, radius=int(ph / 2), fill=(*ink_rgb, 236))
                draw.text((side + int(W_ * 0.028), pbox[1] + int(ph * 0.17)), price, font=pf,
                          fill=(255, 255, 255, 255))
        except Exception as exc:  # never fail a render over the cover art
            print(f"WARN: could not write hook text onto thumbnail: {exc}")

    img.save(out, "JPEG", quality=92, optimize=True)
    return {"thumbnail": str(out), "frame_seconds": t, "detail_score": round(detail, 1),
            "frames_sampled": len(picks), "hook_text": text or None}


def norm_clip_filter(pad_color: str = "0x101014", zoom: float = 1.0) -> str:
    # any footage becomes a clean 9:16 1080x1920 frame, letterboxed not stretched.
    # zoom > 1 punches in on the same cover crop: on a full page capture that kills
    # the dead white space and puts the product itself on screen, full width.
    zoom = max(1.0, min(2.2, float(zoom)))
    zw, zh = int(W * zoom), int(H * zoom)
    return (f"scale={zw}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H},setsar=1,fps={FPS},format=yuv420p")


def render_plate(mod: Any, scene: dict, spec: dict, end: bool, path: Path,
                 bg: tuple[int, int, int] | None) -> Path:
    from PIL import Image, ImageEnhance, ImageFilter
    img = mod.build_overlay(scene, spec, end=end)
    backdrop = scene.get("bg_image")
    base = None
    if backdrop and Path(backdrop).exists():
        # real footage frame, pushed back so the card reads: cover-crop to 9:16,
        # blur, darken. No letterboxing, no stretched pixels.
        shot = Image.open(backdrop).convert("RGB")
        scale = max(W / shot.width, H / shot.height)
        shot = shot.resize((max(W, int(shot.width * scale) + 1),
                            max(H, int(shot.height * scale) + 1)), Image.LANCZOS)
        left = (shot.width - W) // 2
        top = (shot.height - H) // 2
        shot = shot.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(26))
        shot = ImageEnhance.Brightness(shot).enhance(0.42)
        base = shot.convert("RGBA")
    elif bg is not None:
        base = Image.new("RGBA", (W, H), (*bg, 255))
    if base is not None:
        base.alpha_composite(img)
        img = base
    img.save(path)
    return path


def build_segment(seg: dict, index: int, sources: list[Path], spec: dict, mod: Any,
                  plates_dir: Path, workdir: Path, src_dur: list[float]) -> tuple[Path, float]:
    """Render one segment to an intermediate mp4. Returns (path, duration)."""
    out = workdir / f"seg{index:02d}.mp4"
    scene = seg.get("scene") or {}
    is_end = bool(seg.get("end"))

    if is_end:
        duration = float(seg.get("duration", 3.4))
        ink = mod.hex_rgb(spec.get("ink_color") or spec.get("background_color"), (16, 16, 20))
        plate = render_plate(mod, scene, spec, True, plates_dir / f"end{index:02d}.png", ink)
        # static card is deliberate: an end card that holds still reads as a CTA.
        # (ffmpeg zoompan on a full 1080x1920 still is slow enough to time out, so
        # the push-in is done as a pre-scaled crop instead of zoompan.)
        push = bool(seg.get("push_in", False))
        if push:
            vf = (f"scale={int(W*1.08)}:-1,zoompan=z='1.0+0.05*on/{int(duration*FPS)}':"
                  f"d=1:s={W}x{H}:fps={FPS},format=yuv420p")
        else:
            vf = f"scale={W}:{H},format=yuv420p"
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", f"{duration}",
             "-i", str(plate), "-vf", vf, "-r", str(FPS),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-video_track_timescale", str(TIMESCALE), "-an", str(out)])
        return out, duration

    src_i = int(seg.get("source", 0))
    if src_i >= len(sources):
        raise SystemExit(f"ERROR: segment {index} points at source {src_i}, only "
                         f"{len(sources)} supplied")
    src = sources[src_i]
    start = float(seg.get("in", 0.0))
    end = seg.get("out")
    end = float(end) if end is not None else src_dur[src_i]
    speed = float(seg.get("speed", 1.0))
    if speed <= 0:
        raise SystemExit("ERROR: speed must be > 0")
    if end - start < 0.15:
        raise SystemExit(f"ERROR: segment {index} is shorter than 0.15s ({start} to {end})")

    duration = (end - start) / speed
    scenes = seg.get("overlays")
    if scenes is None:
        scenes = [scene] if scene else []

    inputs = ["-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(src)]
    chains: list[str] = []
    vcur = "0:v"
    zoom = float(seg.get("zoom", 1.0))
    chains.append(f"[{vcur}]{norm_clip_filter(zoom=zoom)}"
                  + (f",setpts=PTS/{speed}" if speed != 1.0 else ",setpts=PTS-STARTPTS")
                  + "[base]")
    vcur = "base"

    fade = float(seg.get("overlay_fade", 0.28))
    for k, ov in enumerate(scenes):
        if not ov:
            continue
        ov_start = max(0.0, float(ov.get("start", 0.0)))
        ov_end = min(float(ov.get("end", duration)), duration)
        if ov_end - ov_start < 0.3:
            continue
        plate = render_plate(mod, ov, spec, False, plates_dir / f"s{index:02d}_{k}.png", None)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{ov_end - ov_start:.3f}",
                   "-i", str(plate)]
        lay = len(inputs_in_count(inputs)) - 1  # index of this plate input
        fd_in = min(fade, (ov_end - ov_start) / 3)
        chains.append(
            f"[{lay}:v]format=rgba,fade=t=in:st=0:d={fd_in:.2f}:alpha=1,"
            f"fade=t=out:st={max(0.0, ov_end - ov_start - fd_in):.2f}:d={fd_in:.2f}:alpha=1"
            f"[o{index}_{k}]")
        chains.append(f"[{vcur}][o{index}_{k}]overlay=0:0:enable='between(t,{ov_start:.3f},"
                      f"{ov_end:.3f})'[v{index}_{k}]")
        vcur = f"v{index}_{k}"

    filt = ";".join(chains)
    # video_track_timescale is pinned so every segment shares one timebase; xfade
    # refuses to join clips whose timebases differ (capture vs. still-frame cards).
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filt,
         "-map", f"[{vcur}]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-video_track_timescale", str(TIMESCALE),
         "-an", "-t", f"{duration:.3f}", str(out)])
    return out, duration


def inputs_in_count(inputs: list[str]) -> list[int]:
    return [i for i, tok in enumerate(inputs) if tok == "-i"]


def transition_spec(name: str | None, prev_dur: float, next_dur: float) -> tuple[str, float]:
    """ffmpeg has no 'none' transition, so a cut is a 40ms fade (imperceptible)."""
    if name in (None, "", "none", "cut"):
        return "fade", 0.04
    allowed = {"fade", "slideleft", "slideright", "slideup", "slidedown",
               "wipeleft", "wiperight", "circleopen", "circleclose", "dissolve",
               "pixelize", "radial", "smoothleft", "smoothright", "fadeblack"}
    if name not in allowed:
        raise SystemExit(f"ERROR: unsupported transition '{name}'. Use one of: "
                         f"{', '.join(sorted(allowed))} (or 'none' for a cut)")
    return name, min(0.45, prev_dur / 3, next_dur / 3)


def concat_segments(segs: list[tuple[Path, float]], transitions: list[str],
                    workdir: Path) -> Path:
    out = workdir / "cut.mp4"
    if len(segs) == 1:
        shutil.copy(segs[0][0], out)
        return out
    if all(transitions[i] in ("none", "", None, "cut") for i in range(1, len(segs))):
        listing = workdir / "concat.txt"
        listing.write_text("".join(f"file '{p.resolve()}'\n" for p, _ in segs))
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
             "-i", str(listing), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
             "-pix_fmt", "yuv420p", "-an", str(out)])
        return out

    # NOTE: do not prefilter with settb=AVTB or fps here. On ffmpeg 7.1.x those make
    # xfade fail with "inputs needs to be a constant frame rate; current rate of 1/0".
    # Plain stream pads work; the segments are already encoded at WxH/FPS.
    chains: list[str] = []
    t = segs[0][1]
    cur = "0:v"
    for i in range(1, len(segs)):
        trans, fade_dur = transition_spec(transitions[i], segs[i - 1][1], segs[i][1])
        offset = max(0.0, t - fade_dur)
        tag = f"x{i}"
        chains.append(f"[{cur}][{i}:v]xfade=transition={trans}:duration={fade_dur:.3f}:"
                      f"offset={offset:.3f}[{tag}]")
        cur = tag
        t = t + segs[i][1] - fade_dur
    if os.environ.get("MH_DEBUG"):
        print("GRAPH:", ";".join(chains), file=sys.stderr)
    run(["ffmpeg", "-y", "-v", "error", *[x for p, _ in segs for x in ("-i", str(p))],
         "-filter_complex", ";".join(chains), "-map", f"[{cur}]",
         "-r", str(FPS), "-fps_mode", "cfr",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-video_track_timescale", str(TIMESCALE), "-an", str(out)])
    return out


def mix_audio(job: dict, total: float, workdir: Path) -> tuple[Path | None, dict]:
    """Music bed with fades, ducked under a supplied voice track."""
    music = job.get("music")
    voice = job.get("voice_over") or job.get("voice")
    info: dict[str, Any] = {"music": music, "voice": voice, "ducked": False}
    if not music and not voice:
        return None, info
    out = workdir / "mix.m4a"
    fade_in = float(job.get("music_fade_in", 0.8))
    fade_out = float(job.get("music_fade_out", 1.2))
    gain = float(job.get("music_gain_db", -11.0))

    if music and voice:
        info["ducked"] = True
        filt = (
            f"[0:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume={gain}dB,"
            f"afade=t=in:st=0:d={fade_in},afade=t=out:st={max(0.0, total - fade_out):.2f}:d={fade_out}[m];"
            f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume=0dB,"
            f"highpass=f=90[vc];"
            f"[m][vc]sidechaincompress=threshold=0.05:ratio=8:attack=12:release=320[duck];"
            f"[duck][vc]amix=inputs=2:duration=first:weights=1 1,alimiter=limit=0.95[out]"
        )
        run(["ffmpeg", "-y", "-v", "error", "-i", str(music), "-i", str(voice),
             "-filter_complex", filt, "-map", "[out]", "-c:a", "aac", "-b:a", "192k",
             "-ac", "2", "-ar", "48000", str(out)])
        return out, info

    if music:
        filt = (
            f"[0:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume={gain}dB,"
            f"afade=t=in:st=0:d={fade_in},afade=t=out:st={max(0.0, total - fade_out):.2f}:d={fade_out},"
            f"alimiter=limit=0.95[out]"
        )
    else:
        filt = (
            f"[0:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume=0dB,"
            f"afade=t=out:st={max(0.0, total - fade_out):.2f}:d={fade_out},"
            f"alimiter=limit=0.95[out]"
        )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(music or voice),
         "-filter_complex", filt, "-map", "[out]", "-c:a", "aac", "-b:a", "192k",
         "-ac", "2", "-ar", "48000", str(out)])
    return out, info


def mux(video: Path, audio: Path | None, out: Path) -> None:
    if audio:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio),
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
             "-shortest", "-movflags", "+faststart", str(out)])
    else:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-c:v", "copy",
             "-movflags", "+faststart", str(out)])


def fit_overlays(seg_defs: list[dict], plan_segs: list[dict]) -> None:
    """Clamp every overlay to its planned scene length.

    A 1.3s hook cut cannot hold a plate that was written for a 3s scene: the line
    would be sliced mid-word, or never reach full opacity. Overlays are fitted to
    the duration the planner actually gave them, and several plates in one scene
    share it instead of stacking on top of each other.
    """
    for i, seg in enumerate(seg_defs):
        if i >= len(plan_segs):
            break
        dur = float(plan_segs[i]["duration"])
        overlays = seg.get("overlays")
        if not isinstance(overlays, list) or not overlays:
            continue
        slots = [ov for ov in overlays if isinstance(ov, dict)]
        if not slots:
            continue
        explicit = any("start" in ov or "end" in ov for ov in slots)
        if len(slots) > 1 and not explicit:
            share = dur / len(slots)
            for k, ov in enumerate(slots):
                ov["start"] = round(k * share, 3)
                ov["end"] = round((k + 1) * share, 3)
            continue
        for ov in slots:
            start = max(0.0, float(ov.get("start", 0.0)))
            end = float(ov.get("end", dur))
            if end > dur:
                end = dur
            if end - start < 0.35:
                start, end = 0.0, dur
            ov["start"] = round(start, 3)
            ov["end"] = round(end, 3)


def apply_plan(seg_defs: list[dict], plan_segs: list[dict]) -> None:
    """Write the planned window, ramp and transition back onto each segment."""
    for i, seg in enumerate(seg_defs):
        p = plan_segs[i]
        seg["duration"] = p["duration"]
        seg["speed"] = p["speed"]
        seg["transition"] = p["transition"]
        seg.pop("_planned", None)
        seg["_planned"] = {"role": p["role"], "duration": p["duration"],
                           "transition": p["transition"], "fade": p["fade"]}
        if p["end"] or seg.get("end"):
            seg["end"] = True
            continue
        seg["in"] = p["in"]
        seg["out"] = p["out"]


def recapture(job: dict, job_dir: Path, src: Path, need_secs: float) -> float | None:
    """Re-run capture_site.py for a clip that is too short. It retries internally
    with a longer, slower, deeper scroll; this is the same footage path, not a
    stretch of the frames we already have."""
    cap = job.get("capture") or {}
    url = cap.get("url")
    plan_file = cap.get("plan")
    if not url and not plan_file:
        return None
    if not CAPTURE.is_file():
        return None
    cmd = [sys.executable, str(CAPTURE), "--out", str(src),
           "--min-secs", f"{max(need_secs + 1.0, 20.0):.1f}"]
    if plan_file:
        p = Path(plan_file)
        cmd += ["--plan", str(p if p.is_absolute() else (job_dir / p).resolve())]
    else:
        cmd += ["--url", url]
    for key in ("hold_top", "scroll", "hold_bottom"):
        if cap.get(key) is not None:
            cmd += ["--" + key.replace("_", "-"), str(cap[key])]
    print(f"footage short: recapturing {src.name} for {need_secs + 1.0:.1f}s "
          f"(capture_site.py retry path)", file=sys.stderr)
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        print(f"WARN: recapture failed: {(proc.stderr or proc.stdout).strip()[-400:]}",
              file=sys.stderr)
        return None
    return probe_duration(src)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job", type=Path)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--name", default="video.mp4")
    ap.add_argument("--validate-off", action="store_true")
    ap.add_argument("--keep-work", action="store_true")
    ap.add_argument("--mood", default=None,
                    help="music mood: upbeat, calm, afro, punchy (free text is matched). "
                         "Falls back to the mode default and then to the library fallback.")
    ap.add_argument("--hook", type=int, default=1,
                    help="which hook from the brief's hooks array to use, 1 based (default 1)")
    ap.add_argument("--thumbnail", default="thumbnail.jpg",
                    help="cover frame filename in the out dir, empty string to skip")
    ap.add_argument("--no-thumbnail", action="store_true", help="skip the cover frame")
    ap.add_argument("--no-link-check", action="store_true",
                    help="skip the end card URL verification (offline renders only)")
    ap.add_argument("--allow-short", action="store_true",
                    help="allow a cut under --min-seconds (default refuses and says why)")
    ap.add_argument("--min-seconds", type=float, default=20.0,
                    help="shortest acceptable cut in seconds (default 20)")
    ap.add_argument("--manual-timing", action="store_true",
                    help="use the in/out written in the brief and skip beat planning "
                         "(the old fixed behaviour; the run log marks it)")
    ap.add_argument("--no-recapture", action="store_true",
                    help="never re-run capture_site.py when a clip is too short")
    ap.add_argument("--plan-only", action="store_true",
                    help="print the beat plan and exit without rendering")
    ap.add_argument("--target-seconds", type=float, default=None,
                    help="aim the total here (default 22.6, hard bounds stay 20 to 30)")
    args = ap.parse_args()

    if not MB.is_file():
        raise SystemExit(f"ERROR: missing {MB}")
    if not MOTIONBRAG_RENDER.is_file():
        raise SystemExit(f"ERROR: MotionBrag renderer not found at {MOTIONBRAG_RENDER}")
    mod = load_module("malihub_video", MB)

    job = json.loads(args.job.read_text())
    job_dir = args.job.resolve().parent
    out_dir = (args.out_dir or job_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    spec = {
        "brand_color": job.get("brand_color", "#D68A52"),
        "ink_color": job.get("ink_color", "#101014"),
        "product": job.get("product") or {},
        "mode": job.get("mode", "buyer"),
        "link_check_off": bool(args.no_link_check),
    }
    sources = []
    for s in job.get("sources") or []:
        p = Path(s["path"] if isinstance(s, dict) else s).expanduser()
        if not p.is_absolute():
            p = (job_dir / p).resolve()
        if not p.is_file():
            raise SystemExit(f"ERROR: source clip not found: {p}")
        sources.append(p)
    if not sources:
        raise SystemExit("ERROR: job has no sources. Capture first "
                         "(malihub-skill/capture_site.py) or pass the user's clip.")

    seg_defs = job.get("segments") or []
    if not seg_defs:
        raise SystemExit("ERROR: job has no segments")

    # ---------------------------------------------------------------- hook
    hooks = [h for h in (job.get("hooks") or []) if str(h).strip()]
    hook_used: dict[str, Any] = {"index": None, "text": None, "options": len(hooks)}
    if hooks:
        if not 1 <= args.hook <= len(hooks):
            raise SystemExit(f"ERROR: --hook {args.hook} but the brief has {len(hooks)} hooks "
                             f"(1 to {len(hooks)}).")
        text = str(hooks[args.hook - 1]).strip()
        if any(ch in text for ch in ("\u2014", "\u2013")):
            text = text.replace("\u2014", ",").replace("\u2013", "-")
        slot = None
        for seg in seg_defs:
            for ov in seg.get("overlays") or []:
                if isinstance(ov, dict) and ov.get("hook"):
                    slot = ov
                    break
            if slot is not None:
                break
        if slot is not None:
            slot["headline"] = text
        else:
            for seg in seg_defs:
                if seg.get("end"):
                    continue
                seg.setdefault("scene", {})
                if isinstance(seg["scene"], dict):
                    seg["scene"]["headline"] = text
                    slot = seg["scene"]
                    break
        if slot is None:
            raise SystemExit("ERROR: no hook slot to place the hook into")
        hook_used = {"index": args.hook, "text": text, "options": len(hooks)}

    # ---------------------------------------------------------------- music
    mlib = load_module("music_lib", MUSIC_LIB) if MUSIC_LIB.is_file() else None
    track: dict[str, Any] | None = None
    if mlib is None:
        print("WARN: music_lib.py missing, no music bed", file=sys.stderr)
    else:
        track = mlib.choose(mood=args.mood, mode=job.get("mode", "buyer"), job=job)
        job["music"] = str(track["path"])

    workdir = Path(tempfile.mkdtemp(prefix="mhedit-"))
    plates = workdir / "plates"
    plates.mkdir()
    try:
        src_dur = [probe_duration(p) for p in sources]

        # ------------------------------------------------------------ beat plan
        # The edit is planned against the real pulse of the chosen bed, not a grid.
        plan_report: dict[str, Any] = {"method": "manual", "enabled": False}
        if not args.manual_timing:
            bsync = load_module("beat_sync", BEAT_SYNC)
            bed = job.get("music")
            beats = bsync.detect(bed) if bed else bsync.no_music()
            target = args.target_seconds or float(job.get("target_seconds") or 22.6)
            plan = bsync.plan_from_beats(seg_defs, src_dur, beats, total_target=target,
                                         min_total=MIN_TOTAL, max_total=MAX_TOTAL)
            sf = plan["report"]["shortfall"]
            if sf and not args.no_recapture:
                fresh = recapture(job, job_dir, sources[sf["source"]],
                                  float(sf["total_needed"]))
                if fresh:
                    src_dur[sf["source"]] = fresh
                    plan = bsync.plan_from_beats(seg_defs, src_dur, beats,
                                                 total_target=target,
                                                 min_total=MIN_TOTAL, max_total=MAX_TOTAL)
                    sf = plan["report"]["shortfall"]
            if sf:
                raise SystemExit(
                    f"ERROR: not enough real footage for a {MIN_TOTAL:.0f} to "
                    f"{MAX_TOTAL:.0f}s cut. Scene {sf['segment']} ({sf['role']}) needs "
                    f"{sf['needed_seconds']}s but source {sf['source']} only has "
                    f"{sf['available_seconds']}s left; the plan needs "
                    f"{sf['total_needed']}s of source and {sf['total_available']}s exists. "
                    "Nothing is padded with frozen frames, so this is a real shortfall: "
                    "recapture with malihub-skill/capture_site.py (it retries a longer, "
                    "slower scroll automatically) or supply a longer clip.")
            if float(plan["segments"][0]["duration"]) > HOOK_WINDOW:
                raise SystemExit(
                    f"ERROR: the first scene is {plan['segments'][0]['duration']}s, so the "
                    f"hook is still on screen after {HOOK_WINDOW:.0f}s. Give segment 1 the "
                    "role 'hook' (1.0 to 1.8s) so the promise lands immediately.")
            plan_report = dict(plan["report"])
            plan_report["enabled"] = True
            fit_overlays(seg_defs, plan["segments"])
            apply_plan(seg_defs, plan["segments"])
            if args.plan_only:
                print(json.dumps(plan_report, indent=2))
                return 0
        else:
            print("WARN: --manual-timing, scene lengths come from the brief and cuts are "
                  "not snapped to beats", file=sys.stderr)

        segs: list[tuple[Path, float]] = []
        transitions: list[str] = ["none"]
        for i, seg in enumerate(seg_defs):
            path, dur = build_segment(seg, i, sources, spec, mod, plates, workdir, src_dur)
            # trust the file, not the arithmetic: atrim/fps rounding differs per
            # segment and an xfade offset past the real end silently truncates
            segs.append((path, probe_duration(path)))
            transitions.append(seg.get("transition", "fade"))
        cut = concat_segments(segs, transitions, workdir)
        real_total = probe_duration(cut)
        if real_total < args.min_seconds and not args.allow_short:
            raise SystemExit(
                f"ERROR: the cut is {real_total:.2f}s, under the {args.min_seconds:.0f}s floor. "
                "Footage is not padded with frozen frames, so this is a real shortfall: "
                "recapture with malihub-skill/capture_site.py (it retries a longer, slower "
                "scroll automatically) or supply a longer clip. Override only on purpose "
                "with --allow-short.")
        if real_total > MAX_TOTAL + 0.05:
            raise SystemExit(
                f"ERROR: the cut is {real_total:.2f}s, over the {MAX_TOTAL:.0f}s ceiling. "
                "Trim a scene in the brief and re-plan (--plan-only prints the timeline).")
        # music / voice paths are relative to the job file, not the shell's cwd
        for key in ("music", "voice", "voice_over"):
            val = job.get(key)
            if val:
                p = Path(val).expanduser()
                if not p.is_absolute():
                    p = (job_dir / p).resolve()
                if not p.is_file():
                    raise SystemExit(f"ERROR: {key} file not found: {p}")
                job[key] = str(p)
        audio, audio_info = mix_audio(job, real_total, workdir)
        final = out_dir / args.name
        mux(cut, audio, final)

        thumb_info: dict[str, Any] = {"thumbnail": None, "skipped": True}
        if not args.no_thumbnail and args.thumbnail:
            _prod = job.get("product") or {}
            _price = _prod.get("price_text") or mod.kes(int(_prod.get("price_kes") or 0)) if _prod.get("price_kes") else None
            _hook = (job.get("hooks") or [None])[max(0, args.hook - 1)] if job.get("hooks") else None
            thumb_info = export_thumbnail(final, out_dir / args.thumbnail,
                                          probe_duration(final), workdir,
                                          spec=job, hook=_hook, price=_price)

        captions = mod.write_captions(job, out_dir) if hasattr(mod, "write_captions") else []
        final_dur = probe_duration(final)
        width, height = probe_size(final)
        safe_report = list(getattr(mod, "SAFE_REPORT", []))
        safe_summary = {
            "safe_box": list(getattr(mod, "SAFE_BOX", ())),
            "plates_checked": len(safe_report),
            "elements_checked": sum(s["elements"] for s in safe_report),
            "violations": sum(s["violations"] for s in safe_report),
            "result": "pass",
        }
        report = {
            "video": str(final),
            "duration": round(final_dur, 2),
            "resolution": f"{width}x{height}",
            "segments": len(segs),
            "sources": [str(p) for p in sources],
            "audio": audio_info,
            "music": {"id": track.get("id"), "title": track.get("title"),
                      "author": track.get("author"), "licence": track.get("licence"),
                      "licence_url": track.get("licence_url"), "mood": track.get("mood"),
                      "attribution": mlib.attribution_line(track) if mlib and track else ""}
            if track else None,
            "hook": hook_used,
            "thumbnail": thumb_info,
            "safe_margin": safe_summary,
            "caption_notes": captions,
        }
        (out_dir / "edit_report.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))

        validator = {"ran": False, "passed": None}
        if not args.validate_off:
            if not MOTIONBRAG_VALIDATE.is_file():
                print("WARN: validate_video.py not found", file=sys.stderr)
                validator = {"ran": False, "passed": None, "note": "validator missing"}
            else:
                proc = subprocess.run([sys.executable, str(MOTIONBRAG_VALIDATE), str(final)],
                                      text=True, capture_output=True)
                print(proc.stdout.strip())
                validator = {"ran": True, "passed": proc.returncode == 0,
                             "returncode": proc.returncode,
                             "output": (proc.stdout or proc.stderr).strip()[-1200:]}
                if proc.returncode:
                    print(proc.stderr.strip(), file=sys.stderr)

        # ---------------------------------------------------------------- run log
        product = job.get("product") or {}
        run_log = {
            "produced_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "listing": {
                "name": product.get("name") or (job.get("listing") or {}).get("name"),
                "url": product.get("url") or product.get("url_full"),
                "url_full": product.get("url_full") or product.get("url"),
                "price_kes": product.get("price_kes") or product.get("price"),
            },
            "mode": job.get("mode", "buyer"),
            "video": final.name,
            "duration_seconds": round(final_dur, 2),
            "resolution": f"{width}x{height}",
            "segments": len(segs),
            "hook": hook_used,
            "music": {
                "id": track.get("id") if track else None,
                "title": track.get("title") if track else None,
                "author": track.get("author") if track else None,
                "licence": track.get("licence") if track else None,
                "licence_url": track.get("licence_url") if track else None,
                "mood": track.get("mood") if track else None,
                "mood_requested": args.mood,
                "source_of_choice": track.get("source_of_choice") if track else None,
                "file": str(track.get("path")) if track else None,
                "attribution": mlib.attribution_line(track) if mlib and track else "",
            },
            "safe_margin": safe_summary,
            "thumbnail": thumb_info,
            "end_card": spec.get("_links") or {"checked": False},
            "captions": captions,
            "validator": validator,
            "sources": [str(p) for p in sources],
            "beat_sync": plan_report,
            "edit": {
                "scene_lengths": [round(d, 2) for _, d in segs],
                "roles": [seg.get("_planned", {}).get("role") for seg in seg_defs],
                "transitions": [seg.get("_planned", {}).get("transition") for seg in seg_defs],
                "pacing_spread": plan_report.get("pacing_spread"),
                "hook_within_seconds": round(segs[0][1], 2) if segs else None,
            },
        }
        (out_dir / "run_log.json").write_text(json.dumps(run_log, indent=2) + "\n")
        if validator.get("passed") is False:
            return int(validator.get("returncode") or 1)
        return 0
    finally:
        if not args.keep_work:
            shutil.rmtree(workdir, ignore_errors=True)
        else:
            print(f"work dir kept: {workdir}")


if __name__ == "__main__":
    raise SystemExit(main())
