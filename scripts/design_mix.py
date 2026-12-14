#!/usr/bin/env python3
"""Compose a genuinely different creative direction for each brief.

The failure this script exists to prevent: one layout wearing a new palette.
Every brief gets its own palette, type system, beat count, text alignment,
image treatment, transition grammar and mix of scene builders, and the chosen
directions are logged so the next ad cannot repeat the last look. Output is a
storyboard JSON for storyboard_motion.py.
"""
import argparse
import json
import random
import shutil
from pathlib import Path

from PIL import Image, ImageFont

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
WEIGHTS = {"display-bold": "Bold", "display-medium": "Medium",
           "display": "Regular", "display-light": "Light"}
ALIASES = {"sans": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf",
           "serif": "DejaVuSerif.ttf", "mono": "DejaVuSansMono.ttf"}
W = 1080
IMAGE_ROOT = Path(".")

FAMILIES = [
    {"name": "ink-lime", "bg": "#0E0E0E", "ink": "#FFFFFF", "accent": "#C8FF4D", "deep": "#191919"},
    {"name": "paper-red", "bg": "#F2EFE8", "ink": "#16130F", "accent": "#D33B24", "deep": "#E3DDD1"},
    {"name": "cobalt", "bg": "#0F1F49", "ink": "#FFFFFF", "accent": "#7FB0FF", "deep": "#1A2D5E"},
    {"name": "sand-clay", "bg": "#EEE1CE", "ink": "#2A211A", "accent": "#B25C34", "deep": "#DFCDB3"},
    {"name": "midnight-gold", "bg": "#0A0E13", "ink": "#F7F3E7", "accent": "#E2AE48", "deep": "#151C24"},
    {"name": "mint-slab", "bg": "#0C2C25", "ink": "#E9FFF7", "accent": "#57DFA2", "deep": "#123A31"},
    {"name": "violet", "bg": "#17102F", "ink": "#F2ECFF", "accent": "#B58CFF", "deep": "#221643"},
    {"name": "slate-orange", "bg": "#1E222A", "ink": "#F5F7FA", "accent": "#FF7A3D", "deep": "#2A2F39"},
]

TYPESETS = [
    {"name": "display", "head": "display-bold", "small": "display-medium"},
    {"name": "editorial", "head": "serif", "small": "display"},
    {"name": "technical", "head": "display-bold", "small": "mono"},
    {"name": "mono-driven", "head": "mono", "small": "display"},
]

TRANSITIONS = ["cut", "dissolve", "wipe-left", "wipe-up"]


# ------------------------------------------------------------ measurement
def _font(spec, px):
    if spec in WEIGHTS:
        f = ImageFont.truetype(str(FONT_DIR / "SpaceGrotesk.ttf"), max(1, px))
        f.set_variation_by_name(WEIGHTS[spec])
        return f
    return ImageFont.truetype(ALIASES.get(spec, spec), max(1, px))


def fit(text, size, spec, max_w=0.84):
    """Shrink then wrap so a line always fits inside max_w of the canvas."""
    limit = max_w * W
    s = size
    while s > 0.034 and _font(spec, round(s * W)).getlength(text) > limit:
        s = round(s - 0.004, 3)
    if _font(spec, round(s * W)).getlength(text) <= limit:
        return text, s
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if _font(spec, round(s * W)).getlength(trial) <= limit or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return "\n".join(lines[:3]), s


def _lum(hexcolor):
    h = hexcolor.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in chans]
    return .2126 * lin[0] + .7152 * lin[1] + .0722 * lin[2]


def ink_on(surface, light="#FFFFFF", dark="#101010"):
    """Pick whichever ink reads on the surface actually behind it."""
    ratio_light = (max(_lum(surface), _lum(light)) + .05) / (min(_lum(surface), _lum(light)) + .05)
    ratio_dark = (max(_lum(surface), _lum(dark)) + .05) / (min(_lum(surface), _lum(dark)) + .05)
    return light if ratio_light >= ratio_dark else dark


def left_x(text, size, spec, margin=0.085):
    """Centre coordinate that puts a left-aligned block at the margin."""
    longest = max(text.split("\n"), key=lambda l: _font(spec, round(size * W)).getlength(l))
    return round(margin + _font(spec, round(size * W)).getlength(longest) / W / 2, 4)


# ------------------------------------------------------------ layer sugar
def T(text, size, color, x=.5, y=.5, font="display-bold", **kw):
    d = {"type": "text", "text": text, "size": round(size, 4), "color": color,
         "x": x, "y": y, "font": font}
    d.update(kw)
    return d


def BOX(kind, color, w, h, x, y, **kw):
    d = {"type": kind, "color": color, "width": w, "height": h, "x": x, "y": y}
    d.update(kw)
    return d


def IMG(src, w, h, x, y, fit="cover", radius=0.0, **kw):
    d = {"type": "image", "src": src, "width": w, "height": h, "x": x, "y": y,
         "fit": fit, "radius": radius}
    d.update(kw)
    return d


def line(layers, F, v, text, size, spec, y, color=None, grow=.9):
    """An accent rule that grows from nothing instead of sliding off-centre."""
    half = round(min(size * 6, .42), 3) if v["align"] == "center" else round(min(size * 5, .34), 3)
    x = .5 if v["align"] == "center" else v["margin"] + half
    layers.append(BOX("rect", color or F["accent"], half * 2, .006, x, y,
                      keyframes={"scale": [[.15 * grow, .04], [grow, 1, "out"]]}))
    return layers


def photo_panel(layers, F, v, item, w, h, cx, cy, radius=.03, pad=.012, bleed=False):
    """Product imagery is contained inside a tinted panel so nothing is cut off."""
    if bleed:
        path = IMAGE_ROOT / item["image"]
        src_ar = None
        if path.exists():
            with Image.open(path) as probe:
                src_ar = probe.width / probe.height
        frame_ar = w / h
        if src_ar and abs(src_ar - frame_ar) / frame_ar <= .30:
            layers.append(IMG(item["image"], w, h, cx, cy, fit="cover", radius=radius))
            return layers
        bleed = False
    layers.append(BOX("rect", F["deep"], w, h, cx, cy, radius=radius, keyframes={
        "scale": [[0, .93], [v["settle"], 1, "out"]]}))
    layers.append(IMG(item["image"], w - pad * 2, h - pad * 2, cx, cy, fit="contain",
                      radius=max(0, radius - .005)))
    return layers


def text_block(layers, F, v, name, price, cy, size, spec):
    """Name over price, aligned the same way as the rest of the direction."""
    name_txt, name_size = fit(name, size, spec)
    if v["align"] == "center":
        layers.append(T(name_txt, name_size, F["ink"], .5, cy, spec))
        layers.append(T(price, max(.044, name_size * .8), F["accent"], .5, cy + .075, spec))
    else:
        x = left_x(name_txt, name_size, spec, v["margin"])
        layers.append(T(name_txt, name_size, F["ink"], x, cy, spec, align="left"))
        px = left_x(price, max(.044, name_size * .8), spec, v["margin"])
        layers.append(T(price, max(.044, name_size * .8), F["accent"], px, cy + .075, spec, align="left"))
    return layers


# ------------------------------------------------------------ builders
def b_hook_poster(F, v, TS, hook, items, dur):
    """Full-frame colour poster, type slammed in the middle third."""
    txt, size = fit(hook, .115, TS["head"])
    x = .5 if v["align"] == "center" else left_x(txt, size, TS["head"], v["margin"])
    lay = [BOX("rect", F["bg"], 1.04, 1.04, .5, .5,
               keyframes={"scale": [[0, .80], [dur, 1, "linear"]]}),
           T(txt, size, ink_on(F["bg"]), x, .40, TS["head"],
             align="left" if v["align"] == "left" else "center",
             keyframes={"scale": [[0, .7], [dur * .38, 1, "back"]]})]
    line(lay, F, v, "", .10, TS["small"], .50, color=ink_on(F["bg"]))
    lay.append(T(items[0]["price"], .052, ink_on(F["bg"]), x, .615, TS["small"],
                 align="left" if v["align"] == "left" else "center"))
    return ({"duration": dur, "background": F["accent"], "layers": lay,
             "cues": [{"time": .1, "effect": "hit", "gain": .17}]},
            ["poster hook", "type slam"])


def b_hook_marquee(F, v, TS, hook, items, dur):
    """Off-centre corner stamp: type in the lower third, grand rule above."""
    txt, size = fit(hook, .095, TS["head"], max_w=.72)
    lay = [BOX("rect", F["accent"], 1.0, .007, .5, .60,
               keyframes={"scale": [[0, .02], [dur * .45, 1, "out"]]})]
    lay.append(T(txt, size, F["ink"], left_x(txt, size, TS["head"], .10), .70, TS["head"], align="left",
                 keyframes={"x": [[0, -.15], [dur * .4, left_x(txt, size, TS["head"], .10), "out"]]}))
    lay.append(T("malihub", .026, F["accent"],
                 left_x("malihub", .026, TS["small"], .10), .21, TS["small"], align="left"))
    lay.append(T(items[0]["price"], .040, F["accent"],
                 left_x(items[0]["price"], .040, TS["small"], .10), .845, TS["small"], align="left"))
    return ({"duration": dur, "background": F["bg"], "layers": lay,
             "cues": [{"time": .12, "effect": "rise", "lead": .18, "gain": .12}]},
            ["corner stamp hook", "rule wipe"])


def b_hook_vertical(F, v, TS, hook, items, dur):
    """Rotated vertical strip of type on one side, colour block on the other."""
    txt, size = fit(hook, .070, TS["head"], max_w=.70)
    lay = [BOX("rect", F["accent"], .34, 1.0, .83, .5,
               keyframes={"x": [[0, 1.2], [dur * .4, .83, "out"]]})]
    lay.append(T(txt, size, F["ink"], .38, .46, TS["head"],
                 keyframes={"rotation": [[0, -90], [dur * .45, -90, "linear"]],
                            "opacity": [[0, 0], [dur * .25, 1, "out"]]}))
    lay.append(T("malihub", .026, F["accent"], .38, .78, TS["small"]))
    return ({"duration": dur, "background": F["bg"], "layers": lay,
             "cues": [{"time": .15, "effect": "whoosh", "lead": .2, "gain": .12}]},
            ["vertical type hook", "side block"])


HOOKS = [b_hook_poster, b_hook_marquee, b_hook_vertical]


def b_modal_card(F, v, TS, hook, item, dur):
    """One product, one card, generous type. Matte by default."""
    lay = []
    wide = v["card"] == "bleed"
    photo_panel(lay, F, v, item, .80 if not wide else .96, .50 if not wide else .62,
                .5, .40, radius=.04 if not wide else .0, bleed=wide)
    y = .74
    text_block(lay, F, v, item["name"], item["price"], y, .046, TS["head"])
    line(lay, F, v, "", .06, TS["small"], y + .145)
    return ({"duration": dur, "background": F["bg"], "transition": "dissolve",
             "transition_duration": .18, "layers": lay,
             "cues": [{"time": .08, "effect": "pop", "gain": .12}]},
            ["single card", "matte panel" if not wide else "bleed photo"])


def b_caption_band(F, v, TS, hook, item, dur):
    """Image sits high, a solid band carries the words underneath."""
    lay = []
    photo_panel(lay, F, v, item, .84, .46, .5, .38, radius=.02)
    lay.append(BOX("rect", F["accent"], 1.0, .26, .5, .80,
                   keyframes={"y": [[0, 1.05], [dur * .3, .80, "out"]]}))
    name_txt, name_size = fit(item["name"], .044, TS["head"], max_w=.78)
    lay.append(T(name_txt, name_size, ink_on(F["accent"]), .5, .745, TS["head"], start=dur * .16))
    lay.append(T(item["price"], .050, ink_on(F["accent"]), .5, .850, TS["small"], start=dur * .16))
    return ({"duration": dur, "background": F["bg"], "transition": "wipe-up",
             "transition_duration": .2, "layers": lay,
             "cues": [{"time": .22, "effect": "click", "gain": .13},
                      {"time": dur * .32, "effect": "hit", "gain": .12}]},
            ["caption band", "band slide"])


def b_strip(F, v, TS, hook, item, dur):
    """Editorial strip: a narrow image column beside a big type column."""
    lay = []
    flip = v["flip"]
    ix = .70 if flip else .30
    photo_panel(lay, F, v, item, .38, .66, ix, .48, radius=.02)
    tx = left_x("price", .09, TS["head"], .09 if flip else .57)
    lay.append(T(item["price"].replace("KES ", ""), .095, F["ink"], tx, .38, TS["head"],
                 align="left", keyframes={"x": [[0, tx - .08], [dur * .35, tx, "out"]]}))
    lay.append(T("KES", .028, F["accent"], tx, .30, TS["small"], align="left"))
    name_txt, name_size = fit(item["name"], .034, TS["head"], max_w=.34)
    lay.append(T(name_txt, name_size, F["accent"], tx, .52, TS["small"], align="left"))
    return ({"duration": dur, "background": F["bg"], "transition": "wipe-left",
             "transition_duration": .18, "layers": lay,
             "cues": [{"time": .15, "effect": "rise", "lead": .2, "gain": .11}]},
            ["editorial strip", "asymmetric split"])


def b_orbit(F, v, TS, hook, item, dur):
    lay = [BOX("ellipse", None, .90, .50, .5, .44, stroke=F["accent"], stroke_width=.007,
               keyframes={"scale": [[0, .1], [dur * .42, 1, "out"]]})]
    photo_panel(lay, F, v, item, .62, .62, .5, .44, radius=.30, pad=.06,
                bleed=v["card"] == "bleed")
    text_block(lay, F, v, item["name"], item["price"], .76, .040, TS["small"])
    return ({"duration": dur, "background": F["bg"], "transition": "dissolve",
             "transition_duration": .2, "layers": lay,
             "cues": [{"time": .16, "effect": "rise", "lead": .2, "gain": .12}]},
            ["orbit frame", "radial reveal"])


def b_number(F, v, TS, hook, item, dur):
    """Typographic price scene with a small inset product shot."""
    lay = [IMG(item["image"], .30, .30, .80, .21, fit="contain",
               keyframes={"opacity": [[0, 0], [dur * .3, 1, "out"]],
                          "y": [[0, .26], [dur * .3, .21, "out"]]})]
    lay.append(T("KES", .028, F["accent"], v["margin"] + .03, .48, TS["small"], align="left"))
    lay.append(T(item["price"].replace("KES ", ""), .155, F["ink"],
                 left_x(item["price"].replace("KES ", ""), .155, TS["head"], v["margin"]), .58,
                 TS["head"], align="left",
                 keyframes={"x": [[0, left_x(item["price"].replace("KES ", ""), .155, TS["head"], v["margin"]) + .02],
                                  [dur * .4, left_x(item["price"].replace("KES ", ""), .155, TS["head"], v["margin"]), "out"]]}))
    name_txt, name_size = fit(item["name"], .034, TS["small"], max_w=.62)
    lay.append(T(name_txt, name_size, F["accent"], left_x(name_txt, name_size, TS["small"], v["margin"]), .68,
                 TS["small"], align="left"))
    line(lay, F, v, "", .07, TS["small"], .76)
    return ({"duration": dur, "background": F["bg"], "layers": lay,
             "cues": [{"time": .06, "effect": "hit", "gain": .15}]},
            ["oversized numeral", "inset product"])


def b_tiles(F, v, TS, hook, items, dur):
    lay = []
    cols = 3
    for k, it in enumerate(items[:3]):
        x = .20 + k * .30
        t = dur * (.16 + k * .1)
        lay.append(BOX("rect", F["deep"], .26, .26, x, .40, radius=.02,
                       keyframes={"opacity": [[0, 0], [t, 1, "out"]]}))
        lay.append(IMG(it["image"], .24, .24, x, .40, fit="contain",
                       keyframes={"opacity": [[0, 0], [t, 1, "out"]],
                                  "y": [[0, .52], [t, .40, "out"]]}))
        lay.append(BOX("rect", F["accent"], .26, .004, x, .550,
                       keyframes={"opacity": [[0, 0], [t, 1, "linear"]]}))
        lay.append(T(it["price"], .026, F["ink"], x, .588, TS["small"],
                     keyframes={"opacity": [[0, 0], [t + .05, 1, "out"]]}))
    hook_txt, hook_size = fit(hook, .048, TS["head"], max_w=.8)
    lay.append(T(hook_txt, hook_size, F["ink"], .5, .74, TS["head"]))
    return ({"duration": dur, "background": F["bg"], "transition": "wipe-left",
             "transition_duration": .18, "layers": lay,
             "cues": [{"time": .3, "effect": "click", "gain": .1},
                      {"time": .55, "effect": "click", "gain": .1},
                      {"time": .8, "effect": "click", "gain": .1}]},
            ["tile row", "counted reveals"])


def b_collage(F, v, TS, hook, items, dur):
    lay = []
    for k, it in enumerate(items[:3]):
        t = dur * (.22 + k * .09)
        lay.append(IMG(it["image"], .34, .30, .26 + k * .24, .34 + k * .10, fit="contain",
                       radius=.02,
                       keyframes={"y": [[0, 1.35], [t, .34 + k * .10, "out"]],
                                  "rotation": [[0, -12 + k * 12], [t, -4 + k * 4, "out"]]}))
    hook_txt, hook_size = fit(hook, .050, TS["head"], max_w=.78)
    lay.append(T(hook_txt, hook_size, F["ink"], .5, .76, TS["head"]))
    line(lay, F, v, "", .05, TS["small"], .69)
    return ({"duration": dur, "background": F["bg"], "layers": lay,
             "cues": [{"time": .25, "effect": "pop", "gain": .1},
                      {"time": .5, "effect": "pop", "gain": .1},
                      {"time": .75, "effect": "pop", "gain": .1}]},
            ["collage", "tilted entrances"])


def b_end_stack(F, v, TS, cta, dur):
    """Wordmark on colour with a rule that grows underneath."""
    ink = F["bg"]
    lay = [T("malihub", .150, ink, .5, .45, TS["head"],
             keyframes={"scale": [[0, .88], [dur * .5, 1, "out"]]}),
           T(cta, .044, ink, .5, .575, TS["small"]),
           BOX("rect", ink, .60, .005, .5, .635,
               keyframes={"scale": [[dur * .1, .03], [dur * .55, 1, "out"]]})]
    return ({"duration": dur, "background": F["accent"], "transition": "dissolve",
             "transition_duration": .22, "layers": lay,
             "cues": [{"time": .2, "effect": "chime", "gain": .14}]},
            ["end: centred wordmark", "rule grow"])


def b_end_band(F, v, TS, cta, dur):
    """Band end card: thin accent bar cuts the frame, brand low-left."""
    lay = [BOX("rect", F["accent"], 1.0, .018, .5, .5,
               keyframes={"scale": [[0, .02], [dur * .5, 1, "out"]]}),
           T("malihub", .100, F["ink"], left_x("malihub", .100, TS["head"], .09), .62,
             TS["head"], align="left",
             keyframes={"y": [[0, .70], [dur * .45, .62, "out"]]}),
           T(cta, .034, ink_on(F["bg"], F["accent"], F["ink"]),
             left_x(cta, .034, TS["small"], .09), .70, TS["small"], align="left")]
    return ({"duration": dur, "background": F["bg"], "transition": "wipe-up",
             "transition_duration": .2, "layers": lay,
             "cues": [{"time": .18, "effect": "chime", "gain": .13}]},
            ["end: band card", "bar cut"])


def b_end_inset(F, v, TS, cta, dur):
    """End card as a framed panel inside the colour field."""
    lay = [BOX("rect", F["deep"], .78, .30, .5, .52, radius=.02,
               keyframes={"scale": [[0, .85], [dur * .45, 1, "out"]]})]
    lay.append(T("malihub", .085, F["ink"], .5, .47, TS["head"]))
    lay.append(T(cta, .030, F["accent"], .5, .545, TS["small"]))
    lay.append(BOX("rect", F["accent"], .18, .004, .5, .585,
                   keyframes={"scale": [[dur * .2, .03], [dur * .6, 1, "out"]]}))
    return ({"duration": dur, "background": F["bg"], "transition": "dissolve",
             "transition_duration": .2, "layers": lay,
             "cues": [{"time": .16, "effect": "chime", "gain": .13}]},
            ["end: inset panel", "frame reveal"])


ENDS = [b_end_stack, b_end_band, b_end_inset]


PRODUCT_BUILDERS = [b_modal_card, b_caption_band, b_strip, b_orbit, b_number, b_tiles, b_collage]
LIST_BUILDERS = {b_tiles, b_collage}


def make_variant(rng):
    return {"align": rng.choice(["center", "left"]),
            "card": rng.choice(["matte", "bleed"]),
            "flip": rng.random() < .5,
            "margin": rng.choice([.075, .085, .10]),
            "settle": .35,
            "beats": rng.choice([2, 3, 3])}


def signature(job):
    """Geometry fingerprint of a film: layer type and rounded position per scene."""
    out = []
    for scene in job["scenes"]:
        marks = []
        for layer in scene["layers"]:
            key = [layer["type"], round(layer["x"], 1), round(layer["y"], 1)]
            if layer["type"] == "image":
                key += [round(layer["width"], 1), round(layer["height"], 1)]
            marks.append(tuple(key))
        out.append((scene["background"], tuple(sorted(marks))))
    return out


def similarity(a, b):
    """0 = unrelated composition, 1 = identical geometry."""
    flat_a = [m for _, marks in a for m in marks]
    flat_b = [m for _, marks in b for m in marks]
    if not flat_a or not flat_b:
        return 0.0
    set_a = {json.dumps(m) for m in flat_a}
    set_b = {json.dumps(m) for m in flat_b}
    overlap = len(set_a.intersection(set_b)) / len(set_a.union(set_b))
    scene_ratio = min(len(a), len(b)) / max(len(a), len(b))
    return round(.8 * overlap + .2 * scene_ratio, 3)


def compose(brief, ledger, seed=None, _attempt=0):
    rng = random.Random(seed if seed is not None else random.randrange(1 << 20))
    items = brief["items"]
    if len(items) < 3:
        raise ValueError("Need at least 3 verified products")
    v = make_variant(rng)
    recent = ledger.get("recent", [])
    pool = [f for f in FAMILIES if f["name"] not in recent] or FAMILIES
    family = rng.choice(pool)
    typeset = rng.choice(TYPESETS)
    order = PRODUCT_BUILDERS[:]
    rng.shuffle(order)
    last = set(ledger.get("last_builders", []))
    fresh = [b for b in order if b.__name__.replace("b_", "") not in last]
    pool_b = fresh if len(fresh) >= v["beats"] else order
    chosen = pool_b[:v["beats"]]
    duration = float(brief.get("duration", 15))
    hook_dur = round(duration * rng.choice([.14, .17, .20]), 2)
    end_dur = round(duration * rng.choice([.12, .15]), 2)
    body = duration - hook_dur - end_dur
    per = round(body / len(chosen), 2)
    hook_dur = round(hook_dur + body - per * len(chosen), 2)
    scenes, techniques = [], []
    hooks = [h for h in HOOKS if h.__name__.replace("b_hook_", "") != ledger.get("last_hook")] or HOOKS
    ends = [e for e in ENDS if e.__name__.replace("b_end_", "") != ledger.get("last_end")] or ENDS
    hook = rng.choice(hooks)
    end = rng.choice(ends)
    s, tech = hook(family, v, typeset, brief.get("hook", "Real prices."), items, hook_dur)
    scenes.append(s); techniques += tech
    for i, builder in enumerate(chosen):
        subject = items if builder in LIST_BUILDERS else items[i % len(items)]
        s, tech = builder(family, v, typeset, brief.get("hook", ""), subject, per)
        scenes.append(s); techniques += tech
    s, tech = end(family, v, typeset, brief.get("cta", "malihubke.online"), end_dur)
    scenes.append(s); techniques += tech
    scenes[0]["transition"] = "cut"
    for sc in scenes[1:]:
        sc["transition"] = rng.choice(TRANSITIONS)
        if sc["transition"] != "cut":
            sc["transition_duration"] = rng.choice([.16, .2, .24])
    total_frames = round(duration * 30)
    delta = total_frames - sum(round(sc["duration"] * 30) for sc in scenes)
    if delta:
        scenes[-1]["duration"] = round(scenes[-1]["duration"] + delta / 30, 4)
    preset = brief.get("music_preset") or rng.choice(
        ["house", "afro-groove", "corporate", "lofi", "cinematic"])
    job = {"format": brief.get("format", "9:16"),
           "audio": {"preset": preset, "seed": rng.randrange(1, 999),
                     "bpm": rng.choice([96, 108, 120, 124])},
           "scenes": scenes}
    fingerprint = signature(job)
    worst = max([similarity(fingerprint, old) for old in ledger.get("signatures", [])] or [0])
    if worst > .55 and _attempt < 10:
        return compose(brief, ledger, seed=rng.randrange(1 << 20), _attempt=_attempt + 1)
    ledger.setdefault("signatures", [])
    report = {"family": family["name"], "typeset": typeset["name"],
              "geometry_overlap": worst,
              "hook": hook.__name__.replace("b_hook_", ""), "end": end.__name__.replace("b_end_", ""),
              "variant": {k: val for k, val in v.items() if k != "settle"},
              "builders": [b.__name__.replace("b_", "") for b in chosen],
              "techniques": techniques,
              "transitions": [sc.get("transition", "cut") for sc in scenes],
              "beats": len(scenes), "audio": job["audio"]}
    return job, report, family["name"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("brief", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--ledger", type=Path, default=Path("output/.design-ledger.json"))
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    global IMAGE_ROOT
    IMAGE_ROOT = a.brief.resolve().parent
    brief = json.loads(a.brief.read_text())
    ledger = json.loads(a.ledger.read_text()) if a.ledger.exists() else {"recent": []}
    job, report, family = compose(brief, ledger, a.seed)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    assets = a.out_dir / "assets"
    assets.mkdir(exist_ok=True)
    src_root = a.brief.resolve().parent
    for item in brief["items"]:
        src = Path(item["image"])
        src = src if src.is_absolute() else src_root / src
        shutil.copy2(src, assets / src.name)
    for scene in job["scenes"]:
        for layer in scene["layers"]:
            if layer["type"] == "image":
                layer["src"] = str(Path("assets") / Path(layer["src"]).name)
    (a.out_dir / "storyboard.json").write_text(json.dumps(job, indent=2))
    (a.out_dir / "direction.json").write_text(json.dumps(report, indent=2))
    ledger["recent"] = ([family] + ledger.get("recent", []))[:3]
    ledger["last_builders"] = report["builders"]
    ledger["last_hook"] = report["hook"]
    ledger["last_end"] = report["end"]
    ledger["signatures"] = (ledger.get("signatures") or [])[-2:] + [signature(job)]
    a.ledger.parent.mkdir(parents=True, exist_ok=True)
    a.ledger.write_text(json.dumps(ledger, indent=2))
    print(json.dumps(report, indent=2))
    if a.render:
        import storyboard_motion as sm
        print(json.dumps(sm.render(json.loads((a.out_dir / "storyboard.json").read_text()),
                                   a.out_dir, a.out_dir / "render"), indent=2, default=str))


if __name__ == "__main__":
    main()
