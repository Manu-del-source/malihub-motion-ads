#!/usr/bin/env python3
"""Music library for the MaliHub video pipeline.

One place that answers "which music bed goes under this video".

  music/LIBRARY.json   the manifest: id, mood, title, author, source URL,
                       download URL, licence, licence URL, duration, tags.
  music/<mood>/*.mp3   the audio files, one folder per mood.

Rules this module enforces:
  - a track only plays if it has a manifest entry (see verify_library.py)
  - a mood that does not exist falls back to the default instead of crashing
  - the chosen entry, its licence and its attribution string go back to the
    caller so the run log can record them

Usage from the renderers:

    import music_lib
    track = music_lib.choose(mood=args.mood, mode=job["mode"], job=job)
    job["music"] = str(track["path"])
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SKILL_DIR = Path(__file__).resolve().parent
LIBRARY = SKILL_DIR / "music" / "LIBRARY.json"

ALIASES = {
    "upbeat energy": "upbeat",
    "energy": "upbeat",
    "energetic": "upbeat",
    "happy": "upbeat",
    "calm and premium": "calm",
    "premium": "calm",
    "chill": "calm",
    "soft": "calm",
    "afro and urban": "afro",
    "afrobeat": "afro",
    "urban": "afro",
    "afrohouse": "afro",
    "punchy short percussive": "punchy",
    "percussive": "punchy",
    "drums": "punchy",
    "short": "punchy",
}


def load(path: Path | None = None) -> dict[str, Any]:
    p = path or LIBRARY
    if not p.is_file():
        raise SystemExit(f"ERROR: music manifest missing at {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def normalise_mood(mood: str | None, lib: dict[str, Any] | None = None) -> str:
    lib = lib or load()
    if not mood:
        return lib.get("fallback_mood", "upbeat")
    key = str(mood).strip().lower().replace("_", " ").replace("-", " ")
    key = ALIASES.get(key, key)
    if key in lib.get("moods", {}):
        return key
    return lib.get("fallback_mood", "upbeat")


def default_mood(mode: str, lib: dict[str, Any] | None = None) -> str:
    lib = lib or load()
    return (lib.get("default_mood_by_mode") or {}).get(mode) or lib.get("fallback_mood", "upbeat")


def tracks_for(mood: str, lib: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    lib = lib or load()
    return [t for t in lib.get("tracks", []) if t.get("mood") == mood]


def choose(mood: str | None = None, mode: str = "buyer", job: dict[str, Any] | None = None,
           track_id: str | None = None) -> dict[str, Any]:
    """Pick a track. Returns the manifest entry plus a resolved 'path'.

    Order of precedence:
      1. job["music"] (an explicit file path in the brief) wins, and is only
         accepted if it matches a manifest entry
      2. --mood / job["music_mood"] / job["mood"] picks the mood
      3. otherwise the mode default (buyer upbeat, seller afro)
    Within a mood the choice rotates on the job's product name and date, so
    two runs on different listings do not land on the same bed every time.
    """
    lib = load()
    tracks = lib.get("tracks", [])
    by_id = {t["id"]: t for t in tracks}
    by_file = {str(t["file"]): t for t in tracks}
    by_name = {Path(t["file"]).name: t for t in tracks}

    if track_id:
        if track_id not in by_id:
            raise SystemExit(f"ERROR: no track '{track_id}' in the library. "
                             f"Known ids: {', '.join(sorted(by_id))}")
        return _materialise(by_id[track_id])

    explicit = (job or {}).get("music")
    if explicit:
        p = Path(str(explicit)).expanduser()
        rel = str(explicit)
        entry = (by_file.get(rel) or by_name.get(p.name) or by_id.get(p.stem))
        if not entry:
            raise SystemExit(
                f"ERROR: {explicit} has no entry in music/LIBRARY.json. "
                "Add it with author, source URL, licence and licence URL, or pick "
                "a library track with --mood. Unlicensed audio is not rendered.")
        if not p.is_absolute():
            p = SKILL_DIR / rel
        if not p.is_file():
            raise SystemExit(f"ERROR: manifest entry {entry['id']} points at a missing file: {p}")
        out = dict(entry)
        out["path"] = p
        out["source_of_choice"] = "brief"
        return out

    wanted = mood or (job or {}).get("music_mood") or (job or {}).get("mood")
    mood_key = normalise_mood(wanted, lib) if wanted else normalise_mood(default_mood(mode, lib), lib)
    pool = tracks_for(mood_key, lib)
    if not pool:
        mood_key = lib.get("fallback_mood", "upbeat")
        pool = tracks_for(mood_key, lib)
    if not pool:
        raise SystemExit("ERROR: music library has no tracks at all")

    seed_src = json.dumps([(job or {}).get("product", {}).get("name", ""),
                          (job or {}).get("mode", mode),
                          (job or {}).get("date", "")])
    pick = int(hashlib.sha256(seed_src.encode("utf-8")).hexdigest(), 16) % len(pool)
    out = _materialise(pool[pick])
    out["mood"] = mood_key
    out["source_of_choice"] = "mood"
    return out


def _materialise(entry: dict[str, Any]) -> dict[str, Any]:
    p = SKILL_DIR / entry["file"]
    if not p.is_file():
        raise SystemExit(f"ERROR: manifest entry {entry['id']} points at a missing file: {p}")
    out = dict(entry)
    out["path"] = p
    return out


def attribution_line(entry: dict[str, Any]) -> str:
    """Human readable credit, empty for CC0."""
    if not entry.get("attribution_required"):
        return ""
    return (f"Music: {entry['title']} by {entry['author']} "
            f"({entry.get('licence_short', 'CC BY')}, {entry['licence_url']})")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Pick a MaliHub music bed")
    ap.add_argument("--mood", default=None)
    ap.add_argument("--mode", default="buyer", choices=["buyer", "seller"])
    ap.add_argument("--track", default=None)
    a = ap.parse_args()
    t = choose(mood=a.mood, mode=a.mode, track_id=a.track)
    print(json.dumps({k: (str(v) if k == "path" else v) for k, v in t.items()}, indent=2))
