# Standalone footage editor

Use local real footage, site recordings, or studio film exports. No external MotionBrag checkout is required. Python 3.10+, FFmpeg with libx264 and xfade, and ffprobe are required.

Example timeline:

```json
{
  "format": "9:16",
  "music_gain": 0.3,
  "clips": [
    {"path": "hook.mp4", "in": 0.2, "out": 2.2, "fit": "cover"},
    {"path": "product.mp4", "in": 1, "out": 7, "speed": 1.25,
     "grade": "warm", "transition": "wipeleft", "fade": 0.3},
    {"path": "outro.mp4", "in": 0, "out": 4, "transition": "fade"}
  ]
}
```

Optional music is a path to a licence-cleared audio file. Without music, the output has silent AAC. Source clip audio is intentionally muted.

- Formats: 9:16, 4:5, 1:1, 16:9.
- Fit: contain (default, letterboxing) or cover (crop).
- Speed: 0.25 to 4.0; use adjacent source ranges at different speeds for stepped ramps.
- Grades: neutral, warm, muted, vivid. Check product colour accuracy.
- Transitions: cut, fade, wipeleft, slideright, smoothleft, zoomin, fadeblack. Apply to incoming clip.
- Fade: 0.1 to 2 seconds, deducted from total timeline duration when joining.
- Preview: half-resolution. Final: full-resolution.
- Output: video.mp4, cover.jpg, contact_sheet.jpg, edit_report.json.

```sh
python scripts/timeline_editor.py edit.json --out-dir out --plan-only
python scripts/timeline_editor.py edit.json --out-dir preview --preview
python scripts/timeline_editor.py edit.json --out-dir final
```

Use beat_sync.py to inspect beat marks for music-led edits, then set clip ranges and overlap to hit the desired marks. This editor does not automatically synchronize to music. For narration or audio from source clips, use a separate FFmpeg audio mix before delivery. Preview and inspect every cut, then verify final duration and stream codecs with ffprobe. Do not publish automatically.
