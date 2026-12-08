#!/usr/bin/env python3
"""Capture real mobile-style screen footage of a live MaliHub page.

Produces an MP4 screen recording of an actual browser session: the page loads,
then scrolls to the product price block or the listing grid, with short holds.
This is a recording of the real site, not a rendered still.

Usage:
    python3 malihub-skill/capture_site.py --url https://malihubke.online/products/seed-tecno-camon-30 \
        --out output/malihub-video-2026-12-04/tecno-camon-30/capture/raw.mp4

Requires: pip install playwright && python3 -m playwright install chromium
Falls back to nothing: if chromium or the page cannot load, the script exits
non-zero with a clear message so the caller uses a user-supplied clip instead.
"""
from __future__ import annotations

import argparse
import json
import asyncio
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VIEW_W, VIEW_H = 540, 1170          # 9:16 CSS viewport, scaled to 1080x1920 later
SCROLL_STEPS_PER_SEC = 26
MIN_USABLE_SECS = 24.0              # below this the cut cannot reach 20 to 30 seconds
RETRY_STRETCH = 1.8                 # second attempt scrolls this much slower and longer


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], text=True, capture_output=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


async def settle(page, hold: float = 1.0) -> None:
    """Wait for the page to be usable: fonts, first images, no consent banner."""
    try:
        await page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass
    await page.wait_for_timeout(700)
    for label in ("Reject optional", "Accept all", "Accept", "Got it"):
        try:
            btn = page.get_by_role("button", name=label, exact=False).first
            if await btn.count() and await btn.is_visible():
                await btn.click(timeout=2500)
                await page.wait_for_timeout(400)
                break
        except Exception:
            continue
    try:
        await page.evaluate(
            """async () => {
                const imgs = Array.from(document.images).slice(0, 12);
                await Promise.all(imgs.map(i => i.complete && i.naturalWidth
                    ? Promise.resolve()
                    : new Promise(r => { i.addEventListener('load', r, {once: true});
                                         i.addEventListener('error', r, {once: true}); })));
                if (document.fonts && document.fonts.ready) await document.fonts.ready;
            }""")
    except Exception:
        pass
    if hold:
        await page.wait_for_timeout(int(hold * 1000))


async def smooth_scroll(page, dist: int, secs: float, steps_per_sec: int = SCROLL_STEPS_PER_SEC) -> None:
    steps = max(int(secs * steps_per_sec), 2)
    await page.evaluate(
        """async ([dist, steps, ms]) => {
            const start = window.scrollY;
            const sleep = (t) => new Promise(r => setTimeout(r, t));
            for (let i = 1; i <= steps; i++) {
                const t = i / steps;
                const ease = t < 0.5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2;
                window.scrollTo(0, Math.round(start + dist * ease));
                await sleep(ms / steps);
            }
        }""",
        [dist, steps, int(secs * 1000)],
    )


async def record_plan(plan: dict, out_mp4: Path, fps: int, w: int, h: int,
                      rec_w: int, rec_h: int) -> Path:
    """Record a scripted session: several pages, holds and smooth scrolls, one take.

    plan = {"steps": [{"goto": url}, {"hold": secs}, {"scroll_px": px, "dur": secs},
                      {"scroll_frac": 0.8, "dur": secs}, {"scroll_to": "selector"}]}
    All steps run inside one browser context so the recorder captures one clip.
    """
    from playwright.async_api import async_playwright

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.mkdtemp(prefix="mhcap-"))
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=["--force-device-scale-factor=2",
                                                    "--hide-scrollbars",
                                                    "--disable-lcd-text"])
            ctx = await browser.new_context(
                viewport={"width": w, "height": h},
                device_scale_factor=2,
                is_mobile=True,
                has_touch=True,
                user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
                            "(KHTML, like Gecko) Chrome/125.0 Mobile Safari/537.36"),
                record_video_dir=str(tmpdir),
                record_video_size={"width": rec_w, "height": rec_h},
            )
            page = await ctx.new_page()
            first = True
            for step in plan["steps"]:
                if "goto" in step:
                    await page.goto(step["goto"], wait_until="domcontentloaded", timeout=45000)
                    await settle(page, float(step.get("settle", 1.0)))
                    if first:
                        first = False
                elif "hold" in step:
                    await page.wait_for_timeout(int(float(step["hold"]) * 1000))
                elif "scroll_px" in step:
                    await smooth_scroll(page, int(step["scroll_px"]), float(step.get("dur", 2.0)),
                                        int(step.get("steps_per_sec", SCROLL_STEPS_PER_SEC)))
                elif "scroll_frac" in step:
                    vh = await page.evaluate("window.innerHeight")
                    await smooth_scroll(page, int(vh * float(step["scroll_frac"])),
                                        float(step.get("dur", 2.0)),
                                        int(step.get("steps_per_sec", SCROLL_STEPS_PER_SEC)))
                elif "scroll_to" in step:
                    try:
                        el = page.locator(step["scroll_to"]).first
                        await el.scroll_into_view_if_needed(timeout=8000)
                    except Exception:
                        pass
                    await page.wait_for_timeout(int(float(step.get("dur", 1.0)) * 1000))
            await page.wait_for_timeout(200)
            await ctx.close()
            await browser.close()

        raws = sorted(tmpdir.glob("*.webm"), key=lambda f: f.stat().st_mtime)
        if not raws:
            raise RuntimeError("browser produced no video file")
        vf = f"fps={fps}"
        if (rec_w, rec_h) != (1080, 1920):
            vf += ",scale=1080:1920:flags=lanczos"
        vf += ",unsharp=5:5:0.6:5:5:0.0"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raws[-1]),
            "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(out_mp4),
        ], check=True)
        return out_mp4
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


async def record(url: str, out_mp4: Path, hold_top: float, scroll_secs: float,
                 hold_bottom: float, fps: int, scroll_frac: float = 0.45,
                 steps_per_sec: int = SCROLL_STEPS_PER_SEC) -> Path:
    from playwright.async_api import async_playwright

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.mkdtemp(prefix="mhcap-"))
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=["--force-device-scale-factor=2",
                                                    "--hide-scrollbars",
                                                    "--disable-lcd-text"])
            ctx = await browser.new_context(
                viewport={"width": VIEW_W, "height": VIEW_H},
                device_scale_factor=2,
                is_mobile=True,
                has_touch=True,
                user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
                            "(KHTML, like Gecko) Chrome/125.0 Mobile Safari/537.36"),
                record_video_dir=str(tmpdir),
                record_video_size={"width": VIEW_W, "height": VIEW_H},
            )
            page = await ctx.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            # let fonts, images and client hydration settle, screen idle time
            try:
                await page.wait_for_load_state("networkidle", timeout=20000)
            except Exception:
                pass
            await page.wait_for_timeout(1200)
            # dismiss a consent banner so it does not cover the price block
            for label in ("Reject optional", "Accept all", "Accept", "Got it"):
                try:
                    btn = page.get_by_role("button", name=label, exact=False).first
                    if await btn.count() and await btn.is_visible():
                        await btn.click(timeout=2500)
                        await page.wait_for_timeout(400)
                        break
                except Exception:
                    continue
            # wait for hero images to decode so the first held frame is not a placeholder
            try:
                await page.evaluate(
                    """async () => {
                        const imgs = Array.from(document.images).slice(0, 8);
                        await Promise.all(imgs.map(i => i.complete && i.naturalWidth
                            ? Promise.resolve()
                            : new Promise(r => { i.addEventListener('load', r, {once: true});
                                                 i.addEventListener('error', r, {once: true}); })));
                        if (document.fonts && document.fonts.ready) await document.fonts.ready;
                    }""")
            except Exception:
                pass
            await page.evaluate("window.scrollBy(0, 2); window.scrollBy(0, -2);")
            await page.wait_for_timeout(int(hold_top * 1000))

            height = await page.evaluate(
                "Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)"
                " - window.innerHeight")
            distance = max(int(height * scroll_frac), 0)
            steps = max(int(scroll_secs * steps_per_sec), 1)
            await page.evaluate(
                """async ([dist, steps, ms]) => {
                    const sleep = (t) => new Promise(r => setTimeout(r, t));
                    for (let i = 1; i <= steps; i++) {
                        const t = i / steps;
                        const ease = t < 0.5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2;
                        window.scrollTo(0, Math.round(dist * ease));
                        await sleep(ms / steps);
                    }
                }""",
                [distance, steps, int(scroll_secs * 1000)],
            )
            await page.wait_for_timeout(int(hold_bottom * 1000))
            await ctx.close()
            await browser.close()

        raws = sorted(tmpdir.glob("*.webm"), key=lambda f: f.stat().st_mtime)
        if not raws:
            raise RuntimeError("browser produced no video file")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raws[-1]),
            "-vf", f"fps={fps},scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(out_mp4),
        ], check=True)
        return out_mp4
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--hold-top", type=float, default=1.8)
    ap.add_argument("--scroll", type=float, default=4.0)
    ap.add_argument("--hold-bottom", type=float, default=1.8)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--plan", type=Path, default=None,
                    help="JSON step plan for a multi page capture (browse page, then listing)")
    ap.add_argument("--width", type=int, default=VIEW_W)
    ap.add_argument("--height", type=int, default=VIEW_H)
    ap.add_argument("--min-secs", type=float, default=MIN_USABLE_SECS,
                    help="minimum usable footage; under this it retries once slower and deeper, "
                         "then fails (default 24, enough for a 20 to 30 second cut)")
    ap.add_argument("--rec-height", type=int, default=0,
                    help="recorded pixel height; width follows the 9:16 ratio (default 2x viewport)")
    args = ap.parse_args()

    try:
        import playwright  # noqa: F401
    except ImportError:
        print("ERROR: playwright not installed. pip install playwright && "
              "python3 -m playwright install chromium", file=sys.stderr)
        return 3
    if not args.plan and not args.url:
        print("ERROR: --url is required unless --plan is given", file=sys.stderr)
        return 2

    plan = json.loads(args.plan.read_text()) if args.plan else None
    min_secs = float(args.min_secs)
    attempts: list[dict] = []
    path: Path | None = None
    # Attempt 1: the brief's own timings. Attempt 2: longer holds and a slower,
    # deeper scroll, because short footage is nearly always a page that scrolled
    # past the useful block too fast. One retry only, then fail loudly. Footage is
    # never padded with frozen frames: a short take is a short take, not a still.
    for attempt in range(1, 3):
        factor = 1.0 if attempt == 1 else RETRY_STRETCH
        scroll_secs = args.scroll * factor
        hold_top = args.hold_top * (1.0 if attempt == 1 else 1.4)
        hold_bottom = args.hold_bottom * (1.0 if attempt == 1 else 1.4)
        steps = SCROLL_STEPS_PER_SEC if attempt == 1 else max(12, int(SCROLL_STEPS_PER_SEC / 1.6))
        frac = 0.45 if attempt == 1 else 0.85
        target = args.out if attempt == 1 else args.out.with_name(args.out.stem + "-retry.mp4")
        try:
            if plan:
                scaled = json.loads(json.dumps(plan))
                for step in scaled.get("steps", []):
                    if "dur" in step and ("scroll_frac" in step or "scroll_px" in step):
                        step["dur"] = float(step["dur"]) * factor
                        if attempt > 1:
                            step["steps_per_sec"] = steps
                            # go deeper as well as slower, so a short page still
                            # gives real footage instead of the same 400px again
                            if "scroll_px" in step:
                                step["scroll_px"] = int(float(step["scroll_px"]) * 1.4)
                            else:
                                step["scroll_frac"] = min(0.95, float(step["scroll_frac"]) * 1.3)
                    if "hold" in step and attempt > 1:
                        step["hold"] = float(step["hold"]) * 1.4
                rec_h = args.rec_height or args.height * 2
                rec_w = int(round(rec_h * 9 / 16 / 2) * 2)
                path = asyncio.run(record_plan(scaled, target, args.fps, args.width,
                                               args.height, rec_w, rec_h))
            else:
                path = asyncio.run(record(args.url, target, hold_top, scroll_secs,
                                          hold_bottom, args.fps, scroll_frac=frac,
                                          steps_per_sec=steps))
        except Exception as exc:
            attempts.append({"attempt": attempt, "error": f"{type(exc).__name__}: {exc}"[:300]})
            print(f"ERROR: capture attempt {attempt} failed: {type(exc).__name__}: {exc}",
                  file=sys.stderr)
            continue
        got = probe_duration(path)
        attempts.append({"attempt": attempt, "file": str(path), "seconds": round(got, 2),
                         "scroll_secs": round(scroll_secs, 1), "scroll_frac": frac,
                         "steps_per_sec": steps, "hold_top": round(hold_top, 2),
                         "hold_bottom": round(hold_bottom, 2)})
        print(f"attempt {attempt}: {got:.2f}s of footage at {path}")
        if got >= min_secs:
            break
        print(f"WARN: {got:.2f}s is under the {min_secs:.0f}s needed for a 20 to 30 second "
              f"cut, retrying the capture slower and deeper", file=sys.stderr)

    report = {"url": args.url, "plan": str(args.plan) if args.plan else None,
              "min_usable_secs": min_secs, "attempts": attempts,
              "output": str(path) if path else None,
              "usable": bool(path and probe_duration(path) >= min_secs)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    (args.out.parent / "capture_report.json").write_text(json.dumps(report, indent=2) + "\n")

    if not path:
        print("ERROR: capture failed on both attempts, no footage at all. Supply a clip.",
              file=sys.stderr)
        return 4
    if not report["usable"]:
        print(f"ERROR: only {probe_duration(path):.2f}s of usable footage after a retry. "
              f"The cut cannot reach 20 to 30 seconds and this capture is not padded with "
              f"frozen frames. Pass a longer clip, or lower --min-secs deliberately.",
              file=sys.stderr)
        return 5
    if path != args.out:
        shutil.copy(path, args.out)
    print(f"captured {args.out} ({probe_duration(args.out):.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
