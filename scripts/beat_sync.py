#!/usr/bin/env python3
"""Beat detection and beat-synced edit planning for the MaliHub video pipeline.

The edit used to run on a fixed grid: every scene the same length, every join the
same decorative transition. This module replaces that with three things that read
the actual material:

  1. real beats from the chosen music bed (librosa on the decoded audio, ffmpeg as
     the decoder), with a loud, recorded fallback to a fixed grid when a track has
     no dependable pulse
  2. deliberately uneven scene durations by role (short hook, long product and
     price holds, quick montage and detail beats)
  3. one transition per cut, chosen by what the cut is doing: hard cut on a strong
     beat, whip slide on a motion moment landing on a weak beat, one crossfade as
     the deliberate breath before the end card, clean static end card

Nothing here guesses. Every number that comes out is either measured from the
audio, measured from the source clip, or explicitly the fallback, and the caller
writes it into run_log.json.

Usage from edit_video.py:

    import beat_sync
    beats = beat_sync.detect(music_path)          # bpm, beat times, method
    plan  = beat_sync.plan(segments, src_dur, beats)
    # plan["segments"]  resolved: role, duration, in, out, speed, transition, fade
    # plan["report"]    beats, cuts, on-beat count, pacing table, shortfall reason
"""
from __future__ import annotations

import math
from typing import Any

SR = 22050
ANALYSIS_SECONDS = 90.0      # enough of the bed to cover any 30 second cut twice over
FALLBACK_BPM = 120.0         # a neutral fixed grid when the track has no usable pulse
MIN_BEATS = 12
MAX_SPACING_CV = 0.30        # inter-beat spread; above this the "beat" is noise
MIN_CONTRAST = 0.18          # onset energy at the beats vs. the whole track
TOLERANCE = 0.30             # a cut this close to a beat counts as on the beat

# Per role timing. min/max are hard bounds the planner will not cross, ideal is the
# starting point before the total is balanced. speed is the default source ramp.
ROLES: dict[str, dict[str, Any]] = {
    "hook":    {"min": 1.0, "max": 1.8, "ideal": 1.4, "speed": 1.00,
                "why": "shortest and punchiest, one idea per cut"},
    "product": {"min": 3.0, "max": 5.0, "ideal": 4.0, "speed": 1.00,
                "why": "hold long enough to read the name and the deciding fact"},
    "price":   {"min": 3.0, "max": 5.0, "ideal": 4.0, "speed": 1.00,
                "why": "the number needs air, never a flash"},
    "detail":  {"min": 1.2, "max": 2.2, "ideal": 1.6, "speed": 1.15,
                "why": "quick, one spec per cut"},
    "montage": {"min": 1.0, "max": 1.8, "ideal": 1.3, "speed": 1.25,
                "why": "fastest cuts in the piece, texture only"},
    "buy":     {"min": 2.4, "max": 3.6, "ideal": 3.0, "speed": 1.00,
                "why": "one instruction, one read"},
    "end":     {"min": 4.0, "max": 5.0, "ideal": 4.6, "speed": 1.00,
                "why": "static plate, the only clean landing"},
}
ROLE_ALIASES = {
    "hook": "hook", "intro": "hook", "opening": "hook",
    "product": "product", "name": "product", "spec": "product",
    "price": "price", "cost": "price", "offer": "price",
    "detail": "detail", "feature": "detail",
    "montage": "montage", "broll": "montage", "texture": "montage",
    "buy": "buy", "cta": "buy", "howto": "buy", "action": "buy",
    "end": "end", "endcard": "end", "outro": "end",
}

# Transition mapping. Deterministic, in priority order, documented in PLAYBOOK.md.
TRANSITION_RULES = [
    ("brief", "an explicit transition on the segment wins over everything"),
    ("first", "the opening cut has nothing to transition from: none"),
    ("end", "the cut into the end card is the one crossfade, the deliberate breath"),
    ("strong", "a cut landing on a strong beat is a hard cut, none"),
    ("motion", "a weak beat inside a montage or detail cut rides a whip slide"),
    ("weak", "any other weak beat still cuts hard, none"),
]
STRONG_PERCENTILE = 60.0     # beats at or above this onset strength are strong
FADE_END = 0.40             # the breath before the end card
FADE_SLIDE = 0.14           # short enough to read as a whip, not a page turn


# ------------------------------------------------------------------ detection
def _grid(bpm: float, span: float) -> list[float]:
    step = 60.0 / bpm
    out: list[float] = []
    k = 0
    while k * step <= span:
        out.append(round(k * step, 4))
        k += 1
    return out


def _fallback(reason: str, span: float = ANALYSIS_SECONDS) -> dict[str, Any]:
    bpm = FALLBACK_BPM
    return {
        "method": "fixed_grid",
        "ok": False,
        "bpm": bpm,
        "confidence": 0.0,
        "beats": _grid(bpm, span),
        "strengths": [],
        "beat_count": int(span * bpm / 60.0),
        "reason": reason,
    }


def detect(path: Any, span: float = ANALYSIS_SECONDS) -> dict[str, Any]:
    """Read the real beats out of the music bed. Never invents a tempo silently."""
    try:
        import librosa
        import numpy as np
    except ImportError:
        return _fallback("librosa is not installed on this machine")
    try:
        y, sr = librosa.load(str(path), sr=SR, mono=True, duration=span)
    except Exception as exc:                                  # noqa: BLE001
        return _fallback(f"the track would not decode: {type(exc).__name__}: {exc}"[:200])
    if y is None or len(y) < sr // 2:
        return _fallback("less than half a second of audio after decoding")

    onset = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beat_times = librosa.beat.beat_track(onset_envelope=onset, sr=sr,
                                               units="time", trim=False)
    tempo = float(np.atleast_1d(tempo)[0])
    beats = [round(float(b), 4) for b in np.atleast_1d(beat_times)]
    if tempo <= 0 or len(beats) < MIN_BEATS:
        return _fallback(f"only {len(beats)} beats found at {tempo:.1f} bpm")

    ibi = np.diff(np.asarray(beats, dtype=float))
    spacing_cv = float(np.std(ibi) / max(1e-6, float(np.mean(ibi))))
    norm = librosa.util.normalize(onset)
    frames = librosa.time_to_frames(np.asarray(beats, dtype=float), sr=sr)
    frames = frames[(frames >= 0) & (frames < len(norm))]
    if len(frames) < MIN_BEATS:
        return _fallback("beats fell outside the analysed audio")
    strengths = [float(norm[f]) for f in frames]
    contrast = float(np.mean(strengths))

    if spacing_cv > MAX_SPACING_CV:
        return _fallback(f"the detected pulse is too irregular (spacing spread "
                         f"{spacing_cv:.2f}, limit {MAX_SPACING_CV})")
    if contrast < MIN_CONTRAST:
        return _fallback(f"no dependable pulse: onset energy at the beats is "
                         f"{contrast:.2f}, under the {MIN_CONTRAST} floor "
                         f"(typical of rubato piano or free ambient)")

    confidence = round(max(0.0, min(1.0,
                         (1.0 - spacing_cv / MAX_SPACING_CV) * min(1.0, contrast / 0.40))), 3)
    return {
        "method": "librosa.beat.beat_track",
        "ok": True,
        "bpm": round(tempo, 1),
        "confidence": confidence,
        "beats": beats,
        "strengths": [round(s, 3) for s in strengths],
        "beat_count": len(beats),
        "spacing_cv": round(spacing_cv, 3),
        "contrast": round(contrast, 3),
        "reason": None,
    }


# ------------------------------------------------------------------- pacing
def norm_role(role: Any, index: int, count: int) -> str:
    if role:
        key = str(role).strip().lower().replace(" ", "").replace("_", "").replace("-", "")
        if key in ROLE_ALIASES:
            return ROLE_ALIASES[key]
    # sensible default by position: first cut is the hook, last is the end card,
    # the body holds long enough to read
    if index == count - 1:
        return "end"
    if index == 0:
        return "hook"
    return "product"


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _allocate(roles: list[tuple[str, dict, float]], target: float) -> list[float]:
    """Balance ideals so the timeline hits target, hook held at its own ideal."""
    durs = [ideal for _, _, ideal in roles]
    fixed = sum(ideal for (role, _, ideal) in roles if role == "hook")
    flex = [i for i, (role, _, _) in enumerate(roles) if role != "hook"]
    if not flex:
        return durs
    ideal_flex = sum(roles[i][2] for i in flex)
    need = target - fixed
    scale = need / ideal_flex if ideal_flex > 0 else 1.0
    # never scale so far that most scenes slam into a bound and the mix goes flat
    scale = _clamp(scale, 0.55, 1.55)
    for i in flex:
        role, spec, _ = roles[i]
        durs[i] = _clamp(roles[i][2] * scale, spec["min"], spec["max"])
    return durs


def _snap(cut_wanted: float, lo: float, hi: float, beats: list[float],
          tol: float) -> tuple[float, float | None]:
    """Nearest beat to the wanted cut, inside the role bounds. Returns (t, beat)."""
    best: float | None = None
    for bt in beats:
        if bt < lo - 1e-9:
            continue
        if bt > hi + 1e-9:
            break
        if best is None or abs(bt - cut_wanted) < abs(best - cut_wanted):
            best = bt
    if best is None:
        return cut_wanted, None
    if abs(best - cut_wanted) <= tol * 2:
        return best, best
    return cut_wanted, None


def _beat_strength(beats: list[float], strengths: list[float], t: float) -> float:
    if not strengths:
        return 0.0
    idx = min(range(len(beats)), key=lambda i: abs(beats[i] - t))
    if abs(beats[idx] - t) > 0.05:
        return 0.0
    return strengths[idx]


def choose_transition(index: int, role: str, beat_strength: float,
                      strong_cut: float, motion: bool,
                      explicit: Any = None,
                      have_strengths: bool = True,
                      whip_n: int = 0) -> tuple[str, float, str]:
    """One transition per cut, by content. Returns (name, seconds, why).

    whip_n is how many whip slides this piece has already used, so the slides
    alternate direction instead of dragging the eye the same way every time.
    """
    whip = "slideleft" if whip_n % 2 == 0 else "slideright"
    if explicit not in (None, ""):
        name = str(explicit).strip().lower()
        if name in ("none", "cut"):
            return "none", 0.0, "brief said cut"
        return name, min(0.45, FADE_SLIDE if name.startswith("slide") else 0.30), \
            "brief named it"
    if index == 0:
        return "none", 0.0, "opening cut, nothing to transition from"
    if role == "end":
        return "fade", FADE_END, "the one crossfade, the breath before the end card"
    if not have_strengths:
        # fixed grid: there is no beat strength to read, so lean on the content only
        if motion and role in ("montage", "detail"):
            return whip, FADE_SLIDE, f"whip slide on a motion cut (fixed grid, {whip})"
        return "none", 0.0, "hard cut (fixed grid, strength unknown)"
    if beat_strength >= strong_cut:
        return "none", 0.0, "hard cut on a strong beat"
    if motion and role in ("montage", "detail"):
        return whip, FADE_SLIDE, f"whip slide on a motion beat (weak beat, {whip})"
    return "none", 0.0, "hard cut on a weak beat"


# --------------------------------------------------------------------- plan
def plan(segments: list[dict], src_dur: list[float], beats: dict[str, Any], *,
         total_target: float = 22.6, min_total: float = 20.0, max_total: float = 30.0,
         tolerance: float | None = None) -> dict[str, Any]:
    """Resolve every segment to a real duration, source window and transition.

    Tolerance is a share of the beat, not a flat slice of a second: at 95 bpm a
    0.30s window already covers half a beat and would flatter the result. Capped
    at the flat TOLERANCE for slower beds.

    Raises nothing about footage here; the caller checks plan['shortfall'].
    """
    n = len(segments)
    if n == 0:
        raise SystemExit("ERROR: no segments to plan")

    beat_list = list(beats["beats"])
    if tolerance is None:
        ibi = [beat_list[i + 1] - beat_list[i] for i in range(len(beat_list) - 1)]
        median_ibi = sorted(ibi)[len(ibi) // 2] if ibi else TOLERANCE * 2
        tolerance = round(min(TOLERANCE, 0.35 * median_ibi), 3)

    roles: list[tuple[str, dict, float]] = []
    for i, seg in enumerate(segments):
        role = norm_role(seg.get("role"), i, n)
        spec = ROLES[role]
        want = seg.get("duration", seg.get("target", spec["ideal"]))
        try:
            want = float(want)
        except (TypeError, ValueError):
            want = float(spec["ideal"])
        roles.append((role, spec, _clamp(want, spec["min"], spec["max"])))

    beat_times = list(beats["beats"])
    strengths = list(beats.get("strengths") or [])
    strong_cut = 0.0
    if strengths:
        ordered = sorted(strengths)
        strong_cut = ordered[min(len(ordered) - 1,
                                 int(len(ordered) * STRONG_PERCENTILE / 100.0))]

    resolved: list[dict[str, Any]] = []
    cuts: list[dict[str, Any]] = []

    # iterate: allocate, snap, measure the real timeline after transition overlap,
    # then absorb the difference into the static end card (which needs no footage)
    durs = _allocate(roles, total_target)
    for attempt in range(4):
        t_prev = 0.0
        durs_snapped: list[float] = []
        cuts = []
        for i in range(n):
            role, spec, _ = roles[i]
            if i == n - 1:
                durs_snapped.append(_clamp(durs[i], spec["min"], spec["max"]))
                continue
            wanted = t_prev + durs[i]
            lo, hi = t_prev + spec["min"], t_prev + spec["max"]
            t_cut, beat_hit = _snap(wanted, lo, hi, beat_times, tolerance)
            if beat_hit is None:
                t_cut = t_prev + _clamp(durs[i], spec["min"], spec["max"])
            durs_snapped.append(round(t_cut - t_prev, 4))
            cuts.append({"index": i + 1, "role": role, "at": round(t_cut, 4),
                         "wanted": round(wanted, 4),
                         "nearest_beat": round(beat_hit, 4) if beat_hit is not None else None,
                         "offset": round(t_cut - beat_hit, 4) if beat_hit is not None else None,
                         "snap_ms": round(1000.0 * (t_cut - wanted), 1),
                         "on_beat": beat_hit is not None,
                         "beat_strength": round(_beat_strength(beat_times, strengths, t_cut), 3)})
            t_prev = t_cut
        durs = durs_snapped

        # transitions + the deliberate overlap they cost
        resolved = []
        overlap = 0.0
        whip_n = 0
        for i, seg in enumerate(segments):
            role, spec, _ = roles[i]
            strength = cuts[i - 1]["beat_strength"] if i > 0 else 0.0
            motion = bool(seg.get("motion", False))
            name, fade, why = choose_transition(i, role, strength, strong_cut, motion,
                                                seg.get("transition"), bool(strengths),
                                                whip_n)
            if name != "none" and fade > 0:
                if name.startswith("slide"):
                    whip_n += 1
                fade = min(fade, durs[i - 1] / 3 if i else 999, durs[i] / 3)
                overlap += fade
            else:
                fade = 0.0
            speed = float(seg.get("speed", spec["speed"]))
            resolved.append({
                "role": role,
                "duration": round(durs[i], 4),
                "speed": speed,
                "transition": name,
                "fade": round(fade, 4),
                "transition_reason": why,
                "motion": motion,
                "end": bool(seg.get("end")),
            })
        real = round(sum(durs) - overlap, 4)
        if min_total <= real <= max_total:
            break
        # absorb into the end card first, it is a still plate
        end_role, end_spec, _ = roles[-1]
        delta = total_target - real
        target_end = _clamp(durs[-1] + delta, end_spec["min"], end_spec["max"])
        if abs(target_end - durs[-1]) > 1e-3:
            durs = list(durs[:-1]) + [target_end]
            continue
        # still out: shift the whole body target and go again
        total_target = _clamp(total_target + delta, min_total + 1.2, max_total - 1.2)
        durs = _allocate(roles, total_target)

    # ---- footage: sequential real windows per source, never a frozen frame
    cursor = [0.0] * len(src_dur)
    shortfall: dict[str, Any] | None = None
    for i, seg in enumerate(segments):
        info = resolved[i]
        if info["end"]:
            info.update({"source": None, "in": None, "out": None})
            continue
        src = int(seg.get("source", 0))
        if src >= len(src_dur):
            raise SystemExit(f"ERROR: segment {i + 1} points at source {src}, only "
                             f"{len(src_dur)} supplied")
        need = info["duration"] * info["speed"]
        start = seg.get("in")
        start = float(start) if start is not None else cursor[src]
        end = start + need
        if end > src_dur[src] - 0.05:
            if shortfall is None:
                shortfall = {
                    "segment": i + 1,
                    "role": info["role"],
                    "needed_seconds": round(need, 2),
                    "available_seconds": round(max(0.0, src_dur[src] - start), 2),
                    "source": src,
                    "total_needed": round(sum(r["duration"] * r["speed"]
                                              for r in resolved if not r["end"]), 2),
                    "total_available": round(sum(src_dur), 2),
                }
        info.update({"source": src, "in": round(start, 4), "out": round(end, 4)})
        cursor[src] = end

    real = round(sum(r["duration"] for r in resolved) - sum(r["fade"] for r in resolved), 4)
    on_beat = sum(1 for c in cuts if c["on_beat"])
    snaps = [abs(c["snap_ms"]) for c in cuts]
    tight = sum(1 for s in snaps if s <= 120.0)
    pacing = [{"index": i + 1, "role": r["role"], "duration": r["duration"],
               "min": ROLES[r["role"]]["min"], "max": ROLES[r["role"]]["max"],
               "transition": r["transition"], "fade": r["fade"],
               "transition_reason": r["transition_reason"]}
              for i, r in enumerate(resolved)]
    dist = [p["duration"] for p in pacing]
    report = {
        "beats": {
            "method": beats["method"],
            "ok": beats["ok"],
            "bpm": beats["bpm"],
            "confidence": beats["confidence"],
            "beat_count": beats["beat_count"],
            "reason": beats["reason"],
            "tolerance_seconds": tolerance,
            "strong_beat_threshold": round(strong_cut, 3),
            "beat_times": [round(b, 3) for b in beat_times],
        },
        "cuts": cuts,
        "cuts_total": len(cuts),
        "cuts_on_beat": on_beat,
        "cuts_within_120ms": tight,
        "mean_snap_ms": round(sum(snaps) / len(snaps), 1) if snaps else None,
        "max_snap_ms": round(max(snaps), 1) if snaps else None,
        "offbeat_cuts": [c["index"] for c in cuts if not c["on_beat"]],
        "transitions_used": {
            name: sum(1 for r in resolved if r["transition"] == name)
            for name in sorted({r["transition"] for r in resolved})
        },
        "pacing": pacing,
        "pacing_spread": {
            "min": round(min(dist), 2),
            "max": round(max(dist), 2),
            "mean": round(sum(dist) / len(dist), 2),
            "cv": round(_cv(dist), 3),
            "note": "coefficient of variation of scene length; 0 would be the old "
                    "equal-slice grid, this is the measured unevenness",
        },
        "timeline_seconds": real,
        "shortfall": shortfall,
    }
    return {"segments": resolved, "report": report}


def _cv(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    if mean <= 0:
        return 0.0
    var = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(var) / mean


def no_music() -> dict[str, Any]:
    """No bed at all: there is nothing to read a pulse from, so say exactly that."""
    return _fallback("no music bed on this job, there is no audio to read a pulse "
                     "from, so cuts fall on a fixed grid")


def plan_from_beats(segments: list[dict], src_dur: list[float],
                    beats: dict[str, Any], **kw: Any) -> dict[str, Any]:
    """plan() with the reason a fallback grid was used carried forward."""
    out = plan(segments, src_dur, beats, **kw)
    if not beats.get("ok"):
        out["report"]["beats"]["fallback_reason"] = beats.get("reason")
    return out


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    ap = argparse.ArgumentParser(description="Read the beats out of a track")
    ap.add_argument("track", type=Path)
    a = ap.parse_args()
    info = detect(a.track)
    print(json.dumps({k: v for k, v in info.items() if k != "beats"}, indent=2))
    print("first beats:", [round(b, 3) for b in info["beats"][:12]])
