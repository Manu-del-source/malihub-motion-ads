# Minimal kinetic interface motion

Reference: Rastin (@rastineskandari), original Shopify concept ad, https://www.instagram.com/reel/Dd90vOrMFRL/ (viewed December 12, 2026). Observed visually: sparse backgrounds, small product thumbnails moving past central copy, emphasized checkout/action pills, vertically scrolling feature words with edge fade, and a clean logo ending. Audio was not inspected. Translate these techniques into original client-specific compositions; do not reproduce the reference's brand, assets, soundtrack, exact sequence or layouts.

Run `python scripts/kinetic_ui.py job.json --out-dir output/kinetic`. The brand-neutral 15-second, 9:16 starter renders:
- 0–4.5s: depth-scaled product-image orbit and central copy.
- 4.5–8s: expanding action pill, click ripple and status change.
- 8–12s: scrolling feature words with opacity falloff and viewport clipping.
- 12–15s: expanding graphic aperture and brand lockup.
- Frame-specific original music/SFX through finish_ad.py; 120 BPM generated grid unless external licensed audio is supplied (not analyzed).

Example:
```json
{"brand":"Example","accent":"#275a91","hook":"Find your next idea","action":"Explore","result":"Discover more","features":["Browse","Choose","Save"],"cta":"example.com","images":["one.png","two.png","three.png"],"music_preset":"corporate"}
```
Three to eight authorized image assets, two to five short feature labels, and a factual action/result. Custom colors: accent, ink, background. Keep strong text contrast. Use fresh scene choreography for each client, and change the order and timing as appropriate. The simulated interaction is conceptual, not a recording of an actual product or proof that an action occurred. No actual 3D model, optical flow, or reference music was used. Output master/video.mp4 and visual review assets. Initial full-resolution smoke test: 15 seconds, 1080x1920, 30 fps, H264/AAC; contact sheet checked. Review playback and sound before publishing.
