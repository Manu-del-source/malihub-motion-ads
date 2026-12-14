# Creative production and finishing

Do not select an engine just because it is installed. Start with brand assets, factual copy, audience, intended platform, and an original storyboard. Reference clips inform pacing and techniques, never copied footage or music. Choose one coherent visual language per film.

| Brief | Visual direction | Sound direction |
|---|---|---|
| Software launch | Real UI capture, macro crops, camera push, masking, action-led cuts | Cinematic or electronic, tactile clicks |
| Fashion | Editorial type, texture, rhythmic match cuts, real garment detail | House or afro-groove |
| Food | Real preparation footage, macro details, motivated speed changes | Warm groove, authentic recorded foley |
| Marketplace | Multiple distinct real products, editorial grid to full-screen reveal | Afro-groove, pop, restrained impacts |
| Luxury product | Verified 3D model or real footage, slow spatial reveals, lighting | Ambient or cinematic |
| Narrated explainer | Verified recording first; meaningful scene changes at phrase marks | Low music bed and selective effects |

A 15-second edit can use 0–2 seconds for a hook, 2–6 for product/context, 6–11 for proof or benefit, 11–15 for payoff and CTA. Adapt to speech and actual music. Avoid repeating the same animation template or product category across briefs. Keep intentional contrast between calm and energetic moments.

## Renderer-neutral mastering

Create a constant-30-fps full-resolution visual MP4 using any appropriate engine. Then use scripts/finish_ad.py to replace its audio with a controlled mix. Existing source audio is discarded: for footage with important original sound, prepare a licensed mixed bed separately or use a different workflow. Export a visual event list from the animation's actual frame numbers, not estimated timestamps.

Example:
```json
{"video":"output/visual.mp4","format":"9:16","preset":"house","events":[{"frame":15,"label":"first reveal","effect":"hit"},{"frame":60,"label":"card slide begins","effect":"whoosh","lead":0.2},{"frame":180,"label":"CTA","effect":"chime","gain":0.15}]}
```

Run python scripts/finish_ad.py finish.json --out-dir output/master.
Frame numbers are zero-based and ordered; lead starts a sound before the visual event. For external licensed music use preset sfx-only or silent and supply music. For verified voice supply voice only when its recording begins at timeline zero; use voice_first.py for phrase conform and verify the transcript. The finisher rejects narration longer than the video. It does not generate narration or automatically analyze music beats. Generated music has a known beat grid; use beat_sync.py for external track analysis, or manually verify markers.

The output includes video.mp4, mix.wav, mix.json, cover.jpg, contact_sheet.jpg and finish_report.json. It verifies decode, H264/AAC, dimensions, 30 fps and duration drift. A successful report is not proof of creative quality.

## Human review gate

Watch the full export with sound, then without sound. Inspect contact sheet and exact frames around cuts. Check first two seconds, readable typography, visible factual product details, consistent typography and colors, clean edges, intentional movement, no unexpected holds, intelligible speech, and CTA hold. Listen for distracting or mistimed effects, unintended silence, abrupt ending and clipping. Correct failed checks and re-export. Only claim effects actually present in the rendered video. Never publish without separate authorization.

Initial smoke test: synthetic 2-second 1080x1920 video, two frame-indexed cues, house preset. Output decoded, H264/AAC, exact two-second visual and audio duration and 30 fps. Four malformed cue cases rejected. This is a technical test, not a finished commercial or a subjective quality assessment.
