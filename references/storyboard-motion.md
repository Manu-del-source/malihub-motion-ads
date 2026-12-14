# Original storyboard motion

Use this engine when a brief calls for original 2D motion design and no fixed renderer fits. It has no brand, scene order, palette or musical default beyond silent mastering. Unlike the fixed recipe scripts, every layer and scene is authored by the agent. For footage, 3D or genuinely custom transitions, use the timeline, Blender or a bespoke engine instead.

## Creative brief first

1. Establish the audience, offer, verified claims, brand constraints, available assets and format.
2. Propose at least two substantially different directions internally. Pick the one that serves the brief. If this is a new version, compare it with the last job and change at least three of story order, framing/layout, typography, motion vocabulary, timing, source assets, shot scale and audio direction. Honor the brand palette if mandated; don't just recolor an old storyboard.
3. Author a fresh JSON from a blank file. Choose sequence, individual layers, time and visual/music accents from the brief; do not start from the demo unchanged. Retain intentional brand consistency, not template repetition.
4. Use an authorized real product photo or UI image when applicable; do not make an illustrative panel look like a real app screenshot. Use authorized fonts and soundtrack. Narration must match verified phrases; for speech-led work establish phrase timing first.
5. Render, inspect contact sheet and actual playback, listen for cue alignment, and revise. Preserve the editable storyboard with output.

## CLI

```sh
python scripts/storyboard_motion.py path/to/new-job.json --out-dir out/new-campaign
```

Requires Python, Pillow, FFmpeg/ffprobe and the existing finish_ad/audio_studio dependencies. Output: visuals.mp4, finish_job.json, master/video.mp4 (H.264/AAC), master/mix.wav, master/cover.jpg, master/contact_sheet.jpg and master/finish_report.json. Report validates format, not creative quality. The same exact input produces deterministic visuals; a new creative direction requires a new storyboard, not a different seed.

## Schema

- Top level: format (9:16, 4:5, 1:1, 16:9), audio (finish_ad options: preset, seed, bpm, authorized music or voice path) and scenes (a nonempty ordered array).
- Scene: duration in seconds (.2–180; total at most 180), background (Pillow color), layers (ordered back to front), optional transition (cut, dissolve, wipe-left, wipe-up) and transition_duration (seconds, default .25). Transitions use the outgoing scene's held final frame and animate the incoming scene; no overlap or duration loss. First scene must use cut.
- All layers: x, y are center position as fractions of canvas width/height; scale (positive multiplier), rotation (clockwise degrees), opacity (0–1). Defaults .5, .5, 1, 0, 1. Optional start/end specify scene-local visibility seconds. Offscreen positions are allowed for entrances. No automatic safe-area protection: review readable content and platform overlays.
- Text: type text, text, size (fraction of width), color, font (sans, bold, serif, mono or relative/absolute font file), align (left/center/right within multiline text), spacing (fraction of width), max_width (default .92; rejects overlong static text). Add explicit line breaks. Builtin aliases require DejaVu fonts installed.
- Image: type image, src (relative to job), width/height (fractions of frame), fit (cover/contain), radius (fraction of frame width).
- Shapes: type rect or ellipse, width, height, color (optional fill), stroke (optional outline), stroke_width, optional rect radius (fractions of width).
- keyframes: object mapping x/y/scale/rotation/opacity to arrays of [scene-local seconds, value, easing]. Easing governs the interval arriving at that point: linear, smooth, out, in, back. An explicitly supplied time-zero keyframe replaces the initial value. Otherwise the layer's initial value applies. Visibility bounds do not reset the clock. Use distinct tracks and times for choreography; scale and opacity are clamped during overshoot.
- cues: scene-local array with time, effect, optional gain and lead, routed to finish_ad at exact rounded frames. Choose actual meaningful motion accents; a procedural music grid does not automatically beat-sync the visuals. With licensed external music use preset sfx-only or silent, and verified cue points.

Two deliberately different 4-second demos (not finished campaigns) use the same brand text but distinct composition, scene order, palette, animation and audio: examples/storyboard-editorial.json and examples/storyboard-electric.json. They demonstrate the schema only. Do not reproduce them as default ads.

## Boundaries

This is a layered 2D compositor, not a footage editor, particle simulator, 3D renderer, or automatic creative director. For custom masks, animated paths beyond independent tracks, true 3D, footage speed ramps, or generated visuals beyond these primitives, build a brief-specific scene with the existing complementary engines. Preserve fixed recipes for users who explicitly request them.

## Varying the direction between briefs

`design_mix.py` sits in front of this renderer. It picks a palette family, type system, hook grammar, end-card grammar, alignment, image treatment, beat count and builder set that the previous films did not use, then writes the storyboard this renderer consumes. Use it when the brief is a new ad, not a revision: the point is that consecutive films differ in structure, not just colour. Reproducing a previous film is still a deliberate choice, made with `--seed`.
