# Continuous workflow motion

Reference: @creatoroly's Clyro concept, https://www.instagram.com/reel/Dge94PfB0dQ/ (visually inspected December 12, 2026). Observed: blurred kinetic words on blue, grouped integration tiles behind a central pill, percentage progress bar, pointer interacting with a text input, colorful storefront reveal, review-card strip and cart panel. Audio was muted and not verified. Study the visual techniques, not the original artwork, typography choices, brand identity or soundtrack.

Complement (do not replace) the minimal kinetic interface renderer. Use this option when an interaction should cause a visible outcome, such as search to results, configuration to preview, or data entry to an illustrative summary.

`python scripts/workflow_motion.py job.json --out-dir output/workflow`

Example:
```json
{"brand":"Example","hook":"Find your next idea","query":"Studio essentials","progress":"Finding ideas","result":"Explore results","cta":"example.com","accent":"#2846a0","items":[{"name":"Item one","image":"one.png"},{"name":"Item two","image":"two.png"}],"music_preset":"corporate"}
```

The 15-second vertical starter implements typed input and cursor travel, simulated progress with a percentage counter, expansion into a result panel, staggered image tiles, animated selection expansion and a color wipe into a CTA. It accepts two to four authorized images and client-specific factual copy. Use a new visual language and edit timing for each brief. A progress indicator is a stylized narrative device, not measured performance. No fabricated reviews, metrics, integrations, payment outcomes or other product capabilities. The result panel is conceptual, not actual live software; use screen capture for a factual feature demo.

Frame-aligned original audio/SFX are mastered at 120 BPM by default, with optional licensed music replacing the procedural music. External music beats are not automatically analyzed. The renderer produces master/video.mp4 (1080x1920, H264/AAC, 30fps), a cover and contact sheet. This is 2D composition, not true 3D or a reproduction of Clyro's storefront. The first test exported 15s successfully; review actual playback and audio before final delivery.
