# MaliHub Motion Ads

A skill that turns one [MaliHub Kenya](https://malihubke.online) listing into a 30 second motion
graphics film, plus captions and a cover.

![contact sheet](examples/jp-flask/contact_sheet.jpg)

30 seconds. 1080x1350. Drawn frame by frame. No camera, no voiceover, no stock footage.

## New full-screen editor

Use `scripts/studio_film.py` for original studio, editorial or seasonal ads. It accepts the listing JSON plus `style`, `format`, and an optional `features` list of verified facts. Exports 20-second H.264/AAC video, cover, contact sheet and captions in four formats. See [editing playbook](references/editing-playbook.md).

```sh
python scripts/studio_film.py job.json --out-dir out/demo --preview
python scripts/studio_film.py job.json --out-dir out/final
```

## Original fixed-stage format

A designed stage that never moves for the whole film: a header, a fixed 16:9 viewport, a six pill
chapter bar that scrubs in real time, and a footer. All the storytelling happens inside the viewport,
in six chapters:

1. **Problem**, what goes wrong without it
2. **Promise**, the line that reframes it
3. **Product**, the real listing, real photo, real price
4. **Features**, the product's own interface, drawn
5. **Payoff**, the number landing
6. **Outro**, wordmark and address

The chapter bar is the strongest device: each pill is exactly as wide as its chapter is long, and a
playhead sweeps across it while the film runs. That is what makes it read as a film and not a reel.

## Run it

```
pip install -r requirements.txt
python3 scripts/monitor_film.py examples/jp-flask/film.json --out-dir out/jp-flask
```

Output: `out/jp-flask/video.mp4`.

The example in `examples/jp-flask/` is a real render, `example.mp4`, of the JP Flask listing at
KES 1,299.

## What it never does

It does not post. It does not invent a price, a discount or a product fact. It does not put a person,
a voice or stock footage in the film. Every price, name and claim comes from the listing page it read.

## Structure

```
SKILL.md                 the operating instructions
scripts/monitor_film.py  the renderer
scripts/motion_ad3.py    drawn scene renderer, easing helpers shared with the film renderer
scripts/motion_ad.py     older crop card style, kept as a fallback look
scripts/capture_site.py  mobile viewport screen capture of a live page
scripts/music_lib.py     music manifest helper
references/format-spec.md  the measurements, pixel by pixel
music/                   drop licence cleared tracks here, see music/README.md
examples/jp-flask/       a complete working job and its render
```

## Licence

MIT, see LICENSE. The music is not included: bring your own licence cleared tracks.
