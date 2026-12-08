# Campaign styles and audio studio

Use real product images and original copy. Reference edits are inspiration, not source assets.

## Campaign film

```json
{
  "style": "story",
  "products": [
    {"name": "Blender set", "photo": "assets/blender.png"},
    {"name": "Coffee table", "photo": "assets/table.png"}
  ],
  "logo": "assets/logo.png",
  "story": ["Everyday needs.", "New possibilities.", "Find what fits your life."],
  "audio": {"preset": "cinematic", "seed": 17}
}
```

Run `python scripts/campaign_film.py job.json --out-dir output/campaign`, optionally `--preview`. Catalog: spring-like staggered cards and soft shadows. Story: narrative captions and layered product montage. Rhythm: one product swap per beat, with pulse and rotation. All use four sections and a branded outro. The beat grid is rounded to frames; it is not detected from external music. The native canvas is 720x1280, 30 fps, with a 360x640 preview. Outputs video, cover, contact sheet and audio metadata. Supply a PNG logo with transparency when available.

## Audio studio

```json
{
  "duration": 15,
  "preset": "afro-groove",
  "seed": 23,
  "cues": [{"time": 2.5, "effect": "whoosh", "gain": 0.16}, {"time": 5, "effect": "hit"}]
}
```

Run `python scripts/audio_studio.py audio.json --out output/track.wav`. The WAV is stereo 44.1kHz and has a companion JSON containing BPM and generated beat timestamps. Feed the WAV to existing renderers as their music file. Optional BPM (40–200), seed, cues, licensed local music file (use sfx-only or silent preset), and authorized voice track. Voice ducking automatically lowers music during speech. It does not synthesize narration or transcribe speech. Use external beat detection for external music; correct edits manually when confidence is low.

| Preset | Default BPM | Texture |
|---|---:|---|
| cinematic | 76 | slow chord pads |
| afro-groove | 106 | syncopated bass and percussion |
| house | 124 | four-on-the-floor |
| lofi | 82 | relaxed soft plucks |
| corporate | 112 | bright plucks and pulse |
| ambient | 64 | sparse sustained pads |
| festive | 118 | bell-like notes |
| sfx-only | 120 | timed effects only |
| silent | 120 | silence unless cues supplied |

Effects: whoosh, hit, click, pop, rise, chime. Original procedural synthesis, not sampled commercial tracks; not a substitute for a licensed professionally mastered recording. Avoid layering effects over every cut; use an impact for a reveal and quieter clicks for UI. External tracks must be cleared for advertising use. A reel's audio label is not proof of permission. For narration, supply a licensed/authorized recorded voice, with factual script and clean captions. Retain music and caption stems. Never post automatically.

## Choosing styles

Use story for launch films; catalog for multiple products; rhythm for fast social edits; studio/editorial/seasonal for individual listings; fixed-stage for framing; timeline editor for footage. Rotate pacing, audio and scene structure across campaigns rather than recycling the same template. Review real product details, text safe zones, audio mix and duration. Never promise genuine 3D from these 2D renderers.
