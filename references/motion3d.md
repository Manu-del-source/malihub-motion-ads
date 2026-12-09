# Premium commercial motion direction

Create an original shot plan: hook, action or benefit, payoff, brand. Choose camera paths and object motion for meaning, not a generic slideshow. Use true geometry for device shells and imported models only when actually available; photos remain textured planes. Keep assets and copy factual and brand-specific. Do not copy reference reels.

## Job format
Run Blender 4.x, FFmpeg, Python with numpy and audio_studio. CPU Cycles is the default for headless reliability; enable denoise only if the Blender build supports it. Use previews to check framing and material lighting, then render full resolution with adequate samples. Example:
```json
{"duration":2,"fps":12,"width":720,"height":1280,"samples":64,"lens":30,"background":"#163C32","camera":[{"time":0,"location":[2,-3,11],"target":[0,0,0]},{"time":2,"location":[-1,-2,11],"target":[0,0,0]}],"objects":[{"name":"product","type":"card","size":[2.8,2.8],"color":"#D9EFE5","image":"product.png","keys":[{"time":0,"location":[-0.6,0,0.2],"rotation":[0,0,-12]},{"time":2,"location":[0.3,0,0.5],"rotation":[0,0,8]}]},{"name":"brand","type":"text","text":"Example","color":"#C7F5DB","font_size":0.56,"keys":[{"time":0,"location":[0,2.2,0.3]}]}],"audio":{"preset":"cinematic","cues":[{"time":0.2,"effect":"whoosh","gain":0.2}]}}
```
Objects: card/device (beveled shell, optional image texture; choose dimensions matching image aspect), text (extruded lettering), orb (emissive sphere). Each has keys with time, location, rotation in degrees, scale. Camera keys use location and target; all coordinates are world units. Use independently positioned objects to choreograph UI elements rather than moving an entire screenshot. Custom lights accept location, energy, size. Image paths relative to job; outputs include scene.blend, PNG sequence, and mastered video.mp4. Keep source textures accessible when opening scene.blend.

## Editing discipline
- Choose hero framing and inspect multiple intermediate frames. Avoid cropping the main product or overlapping words.
- Use eased movement, brief accent transitions, readable holds and restrained sound effects; match cues to actual movements.
- For masks, shape morphs, optical flow, depth of field and complex compositing, author a custom Blender scene or external compositor as needed; these are not provided by the starter schema.
- Verify full output duration, resolution, video/audio streams, complete decode, visual quality and actual narration if supplied. Low-resolution tests are not final commercial quality.
- Keep 2D editors for footage or lightweight jobs; do not downgrade a requested genuine 3D project without disclosure.
