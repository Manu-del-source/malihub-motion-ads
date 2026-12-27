# Reference-driven editing and voice-first conform

## Inspiration ledger
Study the following as techniques, not assets. Never reproduce the actual soundtrack, graphics, logos, captions or distinctive scene sequence. The original links may require login; mark unavailable references as unverified, not as inspected.
- https://www.instagram.com/reel/Dgid4jnq6L8/ — user reference; specific details unverified.
- https://www.instagram.com/reel/DgaOSUrxleG/ — user reference; specific details unverified.
- https://www.instagram.com/reel/DhNwFQHBjDO/ — previously observed animated cards, soft background and layered composition. Adapt with original MaliHub product imagery, staggered entries, shadow separation, eased settling and clean negative space.
- https://www.instagram.com/reel/DeOan0hvOol/ — previously observed story-centric black caption plates and map/collage aesthetic. Adapt to original typography plates and verified local-market imagery.
- https://www.instagram.com/reel/Dgsbl3OiDZ4/ — user reference; specific details unverified.
- https://www.instagram.com/reel/DemCzYSSDkM/ — user reference; specific details unverified.
- https://www.instagram.com/reel/DeOxEFsItr5/ — user requested better narrator; specific reference audio not verified. Use an authorized natural voice in a similar broad commercial style, never rip the audio.

- https://www.instagram.com/reel/DYSC48Xo9Dy/ — observed @noahmgfx SaaS reel: centered phone mockup, floating notification layers, soft bright background and blur, emphatic kinetic pivot text, dark glowing orbital feature visual, translucent feature card. Audio title visible but audio not audited; use independent original or licensed music.

- https://www.instagram.com/reel/DW94SNQjWE8/ — observed @ptr.aep Shopify concept: app-launch panel, cursor cue, stacked notifications in depth, directional blur and camera kick. Adapt the cascade and rhythmic settling using original messages, no fake order figures.
- https://www.instagram.com/reel/Degx3GahawX/ — observed @divan_raj shopping concept: typed search, keyboard and suggestions, product grid, selected product enlarging into detail, scroll and sticky purchase action. Adapt with real client photos and accurate product facts; do not copy the reference UI or audio. Audio was not audited for either reel.

## Pick a motion language
| Edit | Composition | Timing | Existing route |
|---|---|---|---|
| Shopping interaction | search typing, product tile expansion, product details, scroll, CTA feedback | action-matched motion and clicks | interaction_film.py shopping |
| Notification cascade | layered cards, progressively scaled stack, brief camera kick | staggered pops and impact | interaction_film.py notifications |
| SaaS UI motion | device mockups, floating notification cards, radial glow, bright/dark contrast | stagger, pivot impact, feature reveal, brand hold | saas_motion.py |
| Premium product | floating cards, depth, neutral background, restrained logo | eased stagger and product holds | studio_film.py |
| Brand story | black/cream type, collage, minimal imagery | voice phrases and deliberate pauses | campaign_film.py story + voice_first.py |
| Kinetic typography | short words, bold contrast, masks, directional reveals | accents and stressed syllables | editorial or custom animation |
| Rapid catalog | product swaps, grids, match cuts | detected musical beats | campaign_film.py rhythm |
| Footage commercial | detail shots, practical demonstrations, clean grade | action cuts and J/L audio cuts | timeline_editor.py |
| Seasonal | subtle festive layers, brand palette stays recognizable | rhythmic but readable | studio_film.py seasonal |
| Fixed stage | locked viewport, chapter scrubber | proportional chapters | monitor_film.py |
| 3D product | verified model, turntable, camera/light animation | reveal then hold | Blender if installed; not bundled |

Choose one primary language; do not throw every transition into one ad. Use 2–3 motion motifs, purposeful scale/position/opacity, overshoot only when it suits the brand, and directional continuity. Reserve flashes and impacts for real highlights. Avoid excessive shake, glitch, spinning type, clutter, illegible text and unsupported product claims. Distinguish true 3D from 2D parallax. Use real verified product photos.

## Voice-first workflow (required for narrated campaigns)
1. Write the factual script and choose delivery: warm conversational, deep cinematic, energetic retail, Kenyan English or Kiswahili as appropriate.
2. Obtain an actual recording of this script, not a narrator library preview. Prefer the user-approved Adam-style natural delivery or another authorized neural/human recording. Do not use Flite except for clearly marked drafts. Verify commercial rights.
3. Listen to the entire recording or obtain an accurate transcript and confirm with the user if uncertain. Never infer the words from a filename or pause count. Reject voice samples with unrelated speech.
4. Run `python scripts/voice_first.py --inspect narration.mp3`. Candidate pauses are silence measurements, not recognized words. Assign each phrase a verified start and optionally end; match each to a corresponding visual action. Put the logo on the brand name and give it a readable tail.
5. Design or render scene clips; trim and conform their lengths to the narration, never stretch or chop the master narration merely to fit a fixed visual edit. Preserve natural breathing and emotional pacing.
6. Select a licensed independent music bed or original procedural score; add restrained timed effects. Duck music under speech; master voice, limit peaks and check phone playback.
7. Review actual speech versus screen copy, scene transitions, CTA and logo. If text cannot be verified, disclose and do not label output final or perfectly synced.

### Conform job
```json
{
  "voice": "narration.mp3",
  "transcript_verified": true,
  "lead": 0.15,
  "tail": 1.2,
  "size": [720, 1280],
  "music": "licensed-instrumental.wav",
  "scenes": [
    {"at": 0, "clip": "visuals.mp4", "in": 2.5, "out": 5, "text": "Discover something different."},
    {"at": 2.26, "clip": "visuals.mp4", "in": 5, "out": 7.5, "text": "From everyday essentials to your next great find."},
    {"at": 5.46, "clip": "visuals.mp4", "in": 7.5, "out": 10, "text": "Shop. Discover. Connect."},
    {"at": 7.45, "clip": "visuals.mp4", "in": 12.5, "out": 15, "text": "MaliHub, your marketplace in Kenya."}
  ]
}
```
Illustrative times from the approved 9.3-second narration; measure each new recording, do not reuse blindly. Scene source audio is muted. Optional music is an independent bed, looped as needed; no music yields voice-only. For sound effects use audio_studio.py before supplying the mix as a bed, or edit an independent effects track in the timeline. All scene cuts are hard cuts; pre-render transitions within scene clips or use timeline_editor for more sophisticated joins. Retiming is constant per scene, not optical flow. The script rejects extreme retiming, missing confirmation, invalid boundaries and overlapping captions.

Run `python scripts/voice_first.py job.json --out-dir output/narrated`. Outputs video.mp4, standalone captions.srt and timing.json. Use captions only after confirming text. Export H264/AAC at 30 fps; validate with ffprobe and full decode, inspect sampled frames, and listen to the final mix before publishing.

## Finish checklist
- Hook immediately; use short benefits backed by real listings.
- Verify visual/voice semantic agreement, not just duration.
- Maintain readable typography within phone safe zones; protect logo and CTA from platform chrome.
- Check real assets, product crop, shadows, spacing, motion continuity, grade consistency.
- Ensure no clipped narration or peaks, abrupt audio joins, music overpowering speech, or unrelated voice demo.
- Export 9:16 first, adapt compositions independently for other ratios.
- Never post without explicit authorization.
