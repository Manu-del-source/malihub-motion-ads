# Editing playbook

Use original MaliHub assets and layouts. Study references for techniques, not their exact frames, text, logos or audio.

## Choose the approach
- Studio: real product photo, elegant floating compositions, soft shadows, colour contrast and price reveal. Run studio_film.py.
- Editorial: typography-led, alternating dark and light plates, animated rules. Run studio_film.py with style editorial.
- Seasonal: restrained festive particles and palette, only if requested. Run studio_film.py with style seasonal.
- Film structure: fixed-stage chapter bar, run monitor_film.py.
- Footage-led: use capture_site.py for real page footage, then FFmpeg for cuts and overlays. The legacy edit_video.py relies on external MotionBrag resources; verify dependencies before using it.

## Techniques
- Storyboard the hook, product reveal, verified features, listed price and CTA before editing. Avoid unsupported claims.
- Use short hooks and longer product/price holds. Sample frames for clipped or overlapping text.
- Keyframe scale, translation, opacity and rotation with eased movement. Match motion direction between joins. Use hard cuts for urgency, short dissolves for calm, and wipes/slides for a motivated graphic transition.
- For macro or cinematic shots, use actual user-supplied detail footage or crop only genuine product pixels. Avoid inventing product details.
- Composite real photos over designed backgrounds, use alpha masks, soft shadows and subtle parallax. The studio renderer is 2D, not true 3D. For real 3D assets use Blender only if installed and the product model is verified.
- For advanced kinetic text, masks or timeline composition, use Remotion if available; do not claim it is bundled.
- For footage edits use FFmpeg trim/setpts, crop/scale/pad, eq, xfade and audio filters. Normalize frame rate, size, timebase and pixel format before joining. Add speed ramps in segments, check that footage still looks natural.
- For audio use licence-cleared tracks and effects only. Use beat_sync.py to detect beats when dependencies exist; fixed grid fallback is not measured synchronization. Mix music under speech if explicitly requested, avoid clipping and fade out.
- Optional generated backgrounds or shots require appropriate tools and must not misrepresent the product. Never borrow the reference reel's music or assets.
- Export 9:16 for reels, 4:5 for feed, 1:1 for square and 16:9 for landscape using studio_film.py. Check actual output with ffprobe and review contact sheet.
- Publish nothing without separate explicit authorization.

## Studio job
Use the same listing fields as film.json, plus optional style (studio/editorial/seasonal), format (9:16/4:5/1:1/16:9), and features (array of exact listing facts). Music is optional. Run:

```sh
python scripts/studio_film.py job.json --out-dir output/demo --preview
python scripts/studio_film.py job.json --out-dir output/final
```

Preview is half resolution; final uses the selected full resolution. Both are 20 seconds at 30 fps. Review exports before delivery. No paid services are required.
