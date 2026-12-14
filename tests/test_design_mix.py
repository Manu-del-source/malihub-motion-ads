import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import design_mix as dm  # noqa: E402

BRIEF = {"brand": "MaliHub", "format": "9:16", "duration": 15,
         "hook": "Real listings. Real prices.", "cta": "malihubke.online",
         "items": [{"name": "Edenberg 15-Piece Cookware Set", "price": "KES 14,950", "image": "a.webp"},
                   {"name": "3-Piece Chafing Dish Set", "price": "KES 6,799", "image": "b.webp"},
                   {"name": "4-Piece Gold Hot Pot Set", "price": "KES 4,599", "image": "c.webp"}]}


def test_same_seed_is_deterministic():
    a, ra, _ = dm.compose(BRIEF, {"recent": []}, seed=42)
    b, rb, _ = dm.compose(BRIEF, {"recent": []}, seed=42)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert ra["builders"] == rb["builders"]


def test_consecutive_films_do_not_repeat_the_look():
    ledger = {"recent": []}
    first, r1, fam1 = dm.compose(BRIEF, ledger, seed=1)
    ledger["recent"] = [fam1]
    ledger["last_builders"] = r1["builders"]
    ledger["last_hook"] = r1["hook"]
    ledger["last_end"] = r1["end"]
    second, r2, fam2 = dm.compose(BRIEF, ledger, seed=2)
    assert fam2 != fam1
    assert r2["hook"] != r1["hook"]
    assert r2["end"] != r1["end"]
    assert not set(r2["builders"]).intersection(r1["builders"])


def test_storyboard_hits_the_requested_duration():
    job, _, _ = dm.compose(BRIEF, {"recent": []}, seed=7)
    frames = sum(round(scene["duration"] * 30) for scene in job["scenes"])
    assert frames == 450


def test_text_always_fits():
    for phrase in ("Real listings. Real prices.", "Edenberg 15-Piece Cookware Set",
                   "Edenberg 15-Piece Non-Stick Cookware Set Black", "4-Piece Gold Hot Pot Set"):
        text, size = dm.fit(phrase, .12, "display-bold")
        longest = max(text.split("\n"), key=len)
        width = dm._font("display-bold", round(size * dm.W)).getlength(longest)
        assert width <= .85 * dm.W


def test_geometry_audit_rejects_near_duplicates():
    a, _, _ = dm.compose(BRIEF, {"recent": []}, seed=11)
    sig = dm.signature(a)
    assert dm.similarity(sig, sig) == 1.0
    other, _, _ = dm.compose(BRIEF, {"recent": [], "last_builders": ["strip"]}, seed=12)
    assert dm.similarity(sig, dm.signature(other)) < 1.0
