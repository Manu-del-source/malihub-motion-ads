# Remotion workflow

Use React components for original browser UI, software launches, animated product cards, masks and kinetic typography. Remotion is source-available under its own license; review https://github.com/remotion-dev/remotion/blob/main/LICENSE.md before commercial use.

From engines/remotion:
1. Install Node.js and npm, then npm install. The engine pins Remotion 4.0.549. Keep matching Remotion dependencies.
2. Create public/ and place authorized product images there. Use filenames in props.json (not arbitrary remote URLs). Example:

```json
{"brand":"Example","accent":"#146B52","headline":"Discover more.","cta":"Explore the collection","seconds":12,"products":[{"name":"Product","image":"product.png","detail":"Explore the details"}]}
```

3. Run npm run studio to preview or npm run render -- out/visual.mp4 --props=props.json. For a small test add --scale=0.3333333333. For an installed compatible browser, add --browser-executable=/absolute/path/to/chromium.
4. Check all typography, transitions and images; the supplied composition is a starter, not a substitute for custom creative direction. Create new React scenes for actual software interaction.
5. Use audio_studio.py to generate a separate music/SFX bed with duration matching the video, then mux with FFmpeg (map the new audio, encode AAC, preserve video). For verified narration use voice_first.py. Decode the final and check duration and streams.

The initial environment installed dependencies and bundled the composition successfully. Actual frame rendering was blocked by the local runtime's network-interface permission error, after resolving a missing Chromium binary with a packaged headless runtime. Do not describe this as a completed video render. A normal local environment with browser launch and loopback server support is required. Do not alter sandbox permissions to work around a restriction.
