---
name: malihub-motion-ads
description: Create and edit original commercial videos, product ads, cinematic reels, social promos, software demos, brand stories, typography-led films, seasonal campaigns and listing walkthroughs for any business or client, including MaliHub Kenya. Choose among full-screen studio, editorial, seasonal and fixed-stage styles; use real product assets, factual copy, motion graphics, kinetic typography, voice-first narration, music, sound design, reference-driven video editing and multi-format exports. Never posts.
---

# Commercial Motion & Video Editing

Create original advertising films, reels, brand stories and video edits for any client. MaliHub is the original optional brand profile, not a restriction. Keep the existing skill identifier for compatibility.

Start with [cross-brand editing research](references/cross-brand-editing.md) for a cumulative source ledger, brand profile schema and style recipes. For non-MaliHub projects supply the brand object to campaign_film.py or use the brand-neutral timeline_editor.py and voice_first.py; never inherit MaliHub URLs, colors, currency or claims. The studio and fixed-stage listing renderers below are MaliHub-specific legacy routes.

## Creative direction is not a template (required for every new job)

This is an editing system, not a single ad generator. A new client brief must produce a fresh creative direction. Unless the user explicitly asks to reproduce a previous style, **do not run an existing example unchanged, copy its scene order, or inherit its palette, typography, music, asset selection or camera motion.** Fixed-stage, studio, interaction, kinetic UI, SaaS and workflow scripts are optional recipes, not mandatory outputs.

1. Identify audience, objective, brand guidelines, factual message, assets and output format. Consider at least two visually distinct concepts and choose one for the brief.
2. Write a new beat-by-beat storyboard with visual layout, asset, movement, transition, duration and sound cues. When revising an existing edit, change at least three creative axes (narrative order, framing, typography, pacing, animation, asset selection, audio direction) unless the user requests a narrow change. Honor mandatory brand colors; do not vary them just for novelty.
3. For original layered motion graphics, use [storyboard motion](references/storyboard-motion.md): `python scripts/storyboard_motion.py new-job.json --out-dir output/new-film`. Author every scene, keyframe, layer and palette from scratch. For custom 3D, footage, advanced vector animation or masks, use the complementary engines or write a bespoke renderer. Do not force the brief into an existing template.
4. Keep examples as demonstrations only. Same input should render reproducibly; creative diversity comes from a new authored job, not a random seed or swapping colors alone.
5. Render the actual MP4, review playback and audio, compare against the intended creative direction and revise. Deliver the source storyboard along with the master when practical.

## Continuous motif and editorial motion

For portfolio, brand journey and product storytelling with a recurring visual anchor (a dot, cursor, logo fragment, product silhouette or custom symbol), use the continuous-motion features in [storyboard motion](references/storyboard-motion.md). Track the anchor through the entire film instead of restarting it at each scene. Design a connected series of reveals, transformations, match cuts and changes in scale. Use cubic paths, animated masks, nonuniform scaling, glow and optional 3–9 sample shutter blur. Match the movement to verified musical accents or spoken phrases when authorized audio exists. Use the new `global_layers` timeline and custom layer paths; for true vector shape morphs or 3D use the complementary engines. A reference is a technique study, not a template or permission to copy the source assets or soundtrack.

Reference ledger: [Hammad Mahmood's design journey](https://www.instagram.com/reel/DhS1ZsAio9S/) — visually inspected, muted; the recurring orange dot, bold editorial type, interface selection frames, product cards, glowing control and milestone layouts demonstrate continuity through varied compositions. Do not copy the creator's artwork, claims, palette or sound. Choose an original visual anchor and story for every brand.

## Cinematic dimensional software launches

Reference: [TheJimmy.Vision product launch reel](https://www.instagram.com/reel/DhbdF4bxNL9/) (visually inspected from the filmed laptop display, muted). The inner launch film juxtaposes dimensional feature tiles, luminous curved geometry, abstract color fields and interactive-looking controls. Distinguish the filmed laptop wrapper from the actual software launch animation. Apply the underlying visual techniques to original campaign concepts, not the source brand, artwork, exact layout, voice or music.

For a brief calling for dimensional motion, prefer real 3D geometry and camera movement for hero shots; mix with legible original UI demonstrations, dynamic typography and verified product benefits. Use the [3D motion guide](references/motion3d.md) for independently animated 3D arcs, curve stroke trims, glass-like transmissive materials, emissive surfaces, colored lights and camera choreography. Select a palette from the client's brand. For real screen workflows use authorized captures and factual actions, and clearly distinguish conceptual UI. Never claim a video is rendered if only previews exist. Use a new shot design for each brief.

## Integrated commercial production

Read [creative production and finishing](references/production-finishing.md) before creating a new campaign. Select a style based on the brief, design original scene choreography, and render visuals using the appropriate engine. Use `python scripts/finish_ad.py finish.json --out-dir output/master` for renderer-neutral frame-aligned music and sound effects, optional verified narration, final MP4 and technical checks. For footage edits, use `timeline_editor.py` with continuous `speed_ramp` curves and optional 2–3-frame temporal motion trails; use the exported clip frame marks to synchronize sound effects. See [timeline editing](references/timeline.md). Review the actual export with sound and inspect frames before delivery; technical checks alone do not establish quality.

## Choose a style before rendering

Read [reference-driven editing](references/reference-driven-editing.md) for the inspiration ledger, editing style matrix, voice-first workflow and finish gates. Read [the editing playbook](references/editing-playbook.md) for editing techniques, footage, sound and quality checks. For MaliHub listings, choose the creative direction first. The studio, editorial, seasonal and fixed-stage recipes are optional when suited to the brief; do not use one just because the brand is MaliHub.

For MaliHub studio/editorial/seasonal, prepare the listing JSON below, add `style`, `format` (default 9:16), and `features` (verified facts only), then run `python scripts/studio_film.py job.json --out-dir output/final`. Use `--preview` for half-resolution review. This renderer generates a 20-second video, cover, contact sheet and four caption drafts. Inspect the result before delivery. Do not claim advanced tools are installed without checking.

The following sections describe the original fixed-stage renderer, which remains available as an alternative.

The reference format is a "film structure" spec ad: a designed stage that never moves, a chapter bar
that reads as a live scrubber, and a window in the middle where the whole story plays out in motion
graphics. It looks like a designed film rather than a reel, and that is the point.

Never posts. Files only. Publishing to any brand's social account needs an explicit yes for each post, given outside this skill.

## React motion graphics (Remotion)

For polished browser-style product cards, CSS perspective, spring easing and masks, use the optional Remotion engine in `engines/remotion/`. Read [Remotion workflow](references/remotion.md). Use it for custom motion design, not as a guarantee of high-end quality. Install matching dependencies and verify a working Chromium runtime; if browser launch or local server setup fails, disclose the blocker and use another renderer only with clear labeling.

## Vector motion graphics (Motion Canvas)

For kinetic typography, animated vector shapes, custom easing and sequential feature reveals, use the optional Motion Canvas engine in `engines/motion-canvas/`. Read [Motion Canvas workflow](references/motion-canvas.md). Configure the client job and create bespoke scene choreography; preview in the visual editor, export frames, then master audio and verify the final video. A passing build is not a completed video render.

## Premium 3D commercial pipeline

For custom camera choreography or high-end motion, read [3D motion direction](references/motion3d.md). Use `python scripts/render_motion3d.py job.json --out-dir output/3d --preview` to inspect three real Blender frames, then omit `--preview` for a full render. Design the scene and camera keyframes for each brief; do not reuse a fixed ad sequence. This route supports true 3D geometry, textured screens/cards, lights, materials and independent object transforms, with an editable Blender scene and audio mastering. Product photos on cards remain flat textures, not reconstructed 3D models. Optional animated depth of field, compositor fog glow and cube-to-sphere shape-key morphs are supported. Particle bursts and animated horizontal texture masks are also supported. For arbitrary morphs or masks, build a custom scene; do not claim effects not implemented.

## Minimal kinetic interface motion

For sparse, action-led motion graphics, use `python scripts/kinetic_ui.py job.json --out-dir output/kinetic`. Read [minimal kinetic interface motion](references/kinetic-ui.md) for brand-neutral orbiting thumbnails, expanding action pills, click ripples, scrolling feature typography and aperture reveals. This is a fixed conceptual animation, not actual UI footage. For different choreography use the storyboard engine or edit the renderer itself.

## Continuous workflow motion

For visual input-to-result storytelling, use `python scripts/workflow_motion.py job.json --out-dir output/workflow`. Read [continuous workflow motion](references/workflow-motion.md). It animates typed input, cursor travel, progress counters, expanding result panels, staggered image tiles and selection focus. This complements the minimal kinetic interface style above; retain both as fixed optional recipes. Do not use either as the default for all jobs. Use factual copy and label conceptual interfaces appropriately.

## Mixing designs, not re-skinning one

The failure mode this section exists to prevent: every new brief comes out as the same film with a different colour. Palette swaps are not variety.

For each new brief, run `python scripts/design_mix.py brief.json --out-dir output/<slug> --render`. It composes a direction the brief has not used before: palette family, type system, hook grammar, end-card grammar, text alignment, image treatment (matte panel or bleed), beat count, transition mix and the set of scene builders. It writes `storyboard.json` (rendered by `storyboard_motion.py`), `direction.json` (what it chose, for the report) and `ledger` state so the next run cannot repeat the last look: the previous family, hook, end card and builders are excluded, and a geometry fingerprint rejects any candidate whose layout overlaps the last two films by more than a hair.

Brief schema:
```json
{"brand":"MaliHub","format":"9:16","duration":15,"hook":"Real listings. Real prices.",
 "cta":"malihubke.online","music_preset":"house",
 "items":[{"name":"Edenberg 15-Piece Cookware Set","price":"KES 14,950","image":"cookware.webp"}]}
```
Three or more verified products are required, with the listing's own photo and its exact KES price. `--ledger` defaults to `output/.design-ledger.json`; keep it, it is what stops the repeats. `--seed` reproduces a specific direction.

Rules that still apply: product photos are contained inside a panel rather than cropped, so a wide shot is never sliced; text ink is chosen per surface (`ink_on`) instead of assumed; accent rules grow rather than slide, so no frame catches a bar half off the canvas; prices never drop below the price floor. After rendering, inspect frames: the generator gets geometry right far more often than it gets taste right, and a hero photo that reads badly in a matte panel still needs a different scene, which means editing the storyboard by hand.

What this is not: a guarantee of a good ad. It is a guarantee that two consecutive ads are different films, and that the boring geometry failures are caught before you look. The `design_mix` builders keep the copy factual; they invent no reviews, metrics or prices.

## SaaS motion graphics

For cinematic software launches and notification-led explainers, use `python scripts/saas_motion.py job.json --out-dir output/saas`. This original 9:16 renderer supports 10–30 seconds, a layered phone mockup, staggered notification cards, bright kinetic pivot, dark orbital glow, feature cards and brand reveal. Use a real screen image via `screen` when available; otherwise the device is a stylized concept, not a verified product demo. Supply original factual copy and verified feature labels; no reference assets or soundtrack are reused. Optional `music` is a licensed track; otherwise select `music_preset` from audio_studio. Timing cues are tied to scene boundaries, not claimed as detected external music beats.

Example job:
```json
{"brand":{"name":"Example","accent":"#63E7BB"},"copy":{"hook":"Every order matters.","problem":"Too much to track?","pivot":"Make it simple.","benefit":"Stay organized.","cta":"Meet Example"},"notifications":["New order","Payment received"],"features":["Order overview","Activity"],"duration":15,"music_preset":"cinematic"}
```
Review the rendered MP4 and cover; for narration, use verified voice-first conform rather than fitting an unrelated voice to the animation. Effects are 2D compositing, not true 3D.

## Interactive product and notification edits

Use `python scripts/interaction_film.py job.json --out-dir output/interaction` for two original modes: shopping (typed search, keyboard, product tiles, selected photo expansion, detail scroll and button feedback) and notifications (staggered layered cards with damped camera kicks). Both export 9:16 H264/AAC with timed original music and SFX. Use real supplied product photos and verified claims, or identify the UI as an illustrative concept. No fabricated transaction totals, testimonials or reviews. The transitions are 2D approximations, not genuine 3D or real app recordings.

Shopping job example:
```json
{"mode":"shopping","brand":{"name":"Example Store","accent":"#226E55"},"query":"Boots","products":[{"name":"Ankle boot","image":"boot.png","details":["Lace-up design"]}],"cta":"Explore the collection","duration":15}
```
Notification job example:
```json
{"mode":"notifications","brand":{"name":"Example Store"},"headline":"Keep up with orders","notifications":[{"title":"New order","detail":"Review your order"},{"title":"Stock update","detail":"Review inventory"}],"cta":"Stay organized","duration":15}
```
Optional `music_preset` or licensed `music`; use the latter only with permission. Review framing and button timing; if requiring exact real UI, use verified app screen recordings instead.

## Brand campaigns and audio variation

For brand films rather than individual listings, read [campaign and audio studio](references/campaign-audio.md). Use `scripts/campaign_film.py` with catalog, story or rhythm, and two to eight real product photographs. Use story for narrative launches, catalog for animated multi-product cards, and rhythm for beat-driven product swaps. Provide the real logo as PNG where possible. For every non-MaliHub client supply the custom brand object (name, header, URL, CTA, palette, card label), and custom headlines as needed.

Use `scripts/audio_studio.py` for original cinematic, afro-groove, house, lofi, corporate, ambient, festive, sfx-only and silent audio profiles. Choose a different profile for different briefs. Six timed effects are supported: whoosh, hit, click, pop, rise and chime. Optional authorized voice recordings and licensed music can be mixed with ducking. Procedural music generates its own known beat grid; external tracks require actual beat analysis or manually verified markers. The campaign renderer automatically generates synced audio.

Narration is optional for all full-screen campaigns and real footage; the fixed-stage style below remains narration-free. Do not copy audio from the reference reels. Review all outputs before delivery.

## Voice-over and narrated videos

For narrated campaigns, **start with the actual spoken recording, not a completed video**. Verify the script against the recording; a narrator demo is not usable narration. Inspect pauses with `python scripts/voice_first.py --inspect narration.mp3`. Use verified phrase marks to design scene clips and conform them with `python scripts/voice_first.py job.json --out-dir output/narrated`. Match visual meaning to speech, reveal the logo on the brand phrase, preserve the natural voice, and use a separate licensed music bed. See the [reference-driven guide](references/reference-driven-editing.md) for the job schema.

For a pre-rendered video with fixed timing, or an offline draft only, use `scripts/voiceover.py` to add timed spoken narration and automatic music ducking. Supply a JSON job with video path and segments, each with start time (seconds), original factual text, and optionally a recorded voice file. Use backend flite with voice slt, rms, awb, kal or kal16 for offline synthetic drafts (requires FFmpeg built with libflite). For higher-quality neural voices use backend piper with a locally installed, licensed model; verify installation first. The tool rejects overlapping or overflowing lines rather than cutting off speech. Default retains and ducks the original video audio; set retain_original_audio=false to generate a new audio preset. Output video.mp4, voice.wav, mix.wav, captions.srt (also embedded as optional subtitles) and mix.json. Review pronunciation, timings, voice rights and loudness. Do not claim an offline synthetic draft sounds natural; use an authorized recorded or neural voice for premium campaigns.

Example:
```json
{"video":"output/video.mp4","backend":"flite","voice":"slt","segments":[{"start":0.5,"text":"Better finds, closer to you."},{"start":4,"text":"Discover MaliHub Kenya."}]}
```
Run `python scripts/voiceover.py job.json --out-dir output/narrated`.

## Real footage editing

Use `scripts/timeline_editor.py` for user-supplied clips or verified site capture. Read [timeline specification](references/timeline.md) for the JSON schema, trim and speed settings, colour grades, transitions and export. This standalone route does not require MotionBrag. Source audio is muted; optional licensed music is mixed with a fade. For beat-aligned cuts, analyze the selected track using beat_sync.py, explicitly inspect whether detection succeeded, and set the timeline boundaries accordingly. Never claim a fixed-grid fallback is actual beat detection.

## What it produces

- `video.mp4`, 1080x1350 (4:5), 30 fps, h264 + aac, about 30 seconds
- `cover.jpg`, the frame the feed shows before anyone taps play
- `facebook.txt`, `x.txt`, `instagram.txt`, `tiktok.txt`
- `contact_sheet.jpg`, twelve evenly spaced frames, for checking without playing it

## The stage, and why it never moves

The whole film is one composition. Only the viewport changes content.

- Canvas 4:5, 1080x1350. It does NOT fill a phone screen, it letterboxes on a vertical player. That
  is deliberate: the frame is the design.
- Header, left aligned at 6.25 percent of width: a small wide-tracked amber kicker, then the brand
  name in white bold and a grey phrase on the line under it.
- Viewport: exactly 16:9, 87.4 percent of frame width, horizontally centred, top edge 24 percent down
  the frame, 12 px radius. This element never moves or resizes for the entire film.
- Chapter bar under the viewport: six pills, each pill width exactly proportional to that chapter's
  duration. A white playhead sweeps across in real time. The active pill is filled.
- Footer: handle on the left, "Sound on" with a drawn speaker glyph on the right, hairline above.

If the header, the viewport, the chapter bar or the footer moves, the format is broken. A locked
stage is the whole trick.

## Chapters

Six, in order, with rough durations for a 31 second film:

| chapter | type | seconds | job |
|---|---|---|---|
| Problem | problem | 5.0 | what goes wrong without this, drawn cards, no product yet |
| Promise | promise | 3.0 | the one line that reframes it |
| Product | product | 5.0 | the real listing: photo, name, price, verified chip |
| Features | features | 10.0 | drawn product UI, search, checkout, stats |
| Payoff | payoff | 4.0 | the number landing, confirmation |
| Outro | outro | 4.0 | wordmark, URL, support line |

Durations are the job's to set, but the chapter bar must always stay proportional to whatever is
chosen. Do not equalise the pills.

## Workflow

DIR is `output/malihub-film-YYYY-MM-DD/<slug>/`.

1. Read the live listing page. Take the exact product name, KES price, seller, location, condition
   and stock. No URL or no price: ask once, then stop. Never invent a price.
2. Download the listing's own product photo. Never substitute a stock image.
3. Keep any optional screen recordings as separate reference assets. The primary renderer uses drawn scenes and the original photo.
4. Write `$DIR/film.json` (schema below).
5. Render:

   ```
   python3 scripts/monitor_film.py $DIR/film.json --out-dir $DIR
   ```

   Takes about a minute. Writes `video.mp4`.
6. The renderer generates a cover, contact sheet and four draft captions. Verify: `ffprobe` must report 1080x1350, h264, 30 fps, aac. Then sample twelve frames and look at
   them: no clipped type, no chapter pill out of order, playhead actually moving.
7. Review and tailor the four caption files, keeping claims factual. Public support number is +254795787261. Never the owner's personal
   number.

## film.json

```json
{
  "slug": "jp-flask",
  "title": {"brand": "malihub", "phrase": "beat by beat."},
  "handle": "@malihubke",
  "url_display": "malihubke.online",
  "photo": "examples/jp-flask/photo.webp",
  "listing": {
    "name": "JP Flask",
    "sub": "Black and white, brand new",
    "price": "KES 1,299",
    "seller": "Trendora Kenya",
    "stock": "1 in stock, Nairobi",
    "chip": "Verified seller"
  },
  "chapters": [
    {"name": "Problem",  "type": "problem",  "duration": 5.0},
    {"name": "Promise",  "type": "promise",  "duration": 3.0},
    {"name": "Product",  "type": "product",  "duration": 5.0},
    {"name": "Features", "type": "features", "duration": 10.0},
    {"name": "Payoff",   "type": "payoff",   "duration": 4.0},
    {"name": "Outro",    "type": "outro",    "duration": 4.0}
  ]
}
```

- `slug` names the folder and the end card nothing else.
- `title.brand` is the white bold line, `title.phrase` the grey line under it.
- `handle` and `url_display` appear on the stage and the end card.
- `music` is optional: supply a licence-cleared MP3 relative to the working directory or absolute. Omit it for silent AAC audio.
- `photo` is the listing's real product photo.
- `listing` must include name and price. Optional seller, sub, location, stock and chip are omitted when unknown. Provide `listing_url` at the root for captions. Listing facts come only from the page. `chip` is a claim, so only use a chip the listing supports.
- `chapters` order is fixed. Duration is free, but at least 2 seconds each and 25 to 35 seconds total.

Renderer flags: `--out-dir` (required), `--gain` (music level, default 0.28), `--name` (default
`video.mp4`), `--fade` (music fade out, default 1.5).

## MaliHub listing-specific content rules

- Price always KES with thousands separators: KES 1,299. Never dollars, never 24.5k.
- Product facts come from the listing only. Condition, stock, seller, location, all copied.
- No fake urgency, no invented discounts, no invented guarantees.
- For the fixed-stage style only: no narration and no person on camera. The type carries it. Other styles may use verified narration.
- No em dash and no en dash anywhere: code, copy, captions, files.
- Music fades to silence over the last 1.5 seconds. The film ends in silence, not on a trailing chord.
- Nothing here posts. Ever, unless a human says so for that one post.

## Scripts

- `scripts/voice_first.py` verified narration-first scene conform, pause analysis, mastering, ducking and SRT.\n- `scripts/studio_film.py` full-screen studio, editorial and seasonal renderer.
- `scripts/monitor_film.py` original fixed-stage renderer.
- `scripts/motion_ad3.py` earlier 9:16 drawn-scene renderer. Its easing helpers are imported by
  `monitor_film.py`, so keep it next to it.
- `scripts/motion_ad.py` first crop-card renderer, a fallback style: the real capture inside a card.
- `scripts/motion_ad2.py` frame accurate version of that card style.
- `scripts/malihub_video.py`, `scripts/edit_video.py`, `scripts/beat_sync.py` the older 9:16 caption
  cut renderer: overlay plates, beat detection, transitions. Used by the separate
  malihub-video-marketing skill, included here so the shared code resolves.
- `references/motion-playbook.md` deep notes for the card styles.
- `references/legacy-caption-style.md` the older 9:16 caption style, kept for reference.
- `scripts/capture_site.py` mobile-viewport screen capture of a live page.
- `scripts/music_lib.py` music manifest helper.

## Requirements

Python 3.10+, Pillow, ffmpeg and ffprobe on PATH, playwright and chromium for `capture_site.py`.
DejaVu fonts. See `requirements.txt`.

## Credit

Format studied from @garv_fx's "FlowUp, beat by beat" concept film. This repository is an
independent implementation of that structure for marketplace listings: it uses no asset, footage,
font file, brand element or copy from that film.
