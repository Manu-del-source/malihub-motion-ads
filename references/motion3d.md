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
- Use the built-in rack focus, fog glow and same-topology cube/sphere morph below. For arbitrary shape morphs, masks and optical flow, author a custom scene or compositor; these are not provided by the starter schema.
- Verify full output duration, resolution, video/audio streams, complete decode, visual quality and actual narration if supplied. Low-resolution tests are not final commercial quality.
- Keep 2D editors for footage or lightweight jobs; do not downgrade a requested genuine 3D project without disclosure.

## Advanced controls
- Optional `focus`: `{"fstop":3.2,"keys":[{"time":0,"distance":9},{"time":1,"distance":10}]}` animates the physical camera focus distance in world units. Keep important text readable.
- Optional `glow`: `{"threshold":1}` enables compositor fog glow for emissive highlights. Avoid excessive bloom.
- Object type `morph` creates a subdivided cube with a spherical shape key. Supply `"morph":[{"time":0,"value":0},{"time":1,"value":1}]` alongside transform keys. This is real mesh deformation, not arbitrary logo-to-product morphing.
- Preview sampled frames and verify continuity; use high samples and denoising only on compatible builds. Full-resolution CPU rendering may be slow.

## Particle bursts and texture reveals
- Object type `particles`: supply transform keys plus count (1–120), radius, color, spread, start, stagger, life and optional seed. The burst uses deterministic individual 3D objects with animated trajectories and scale, not a physical fluid simulation.
- On a textured card/device, set `"reveal":[{"time":0,"value":0},{"time":0.8,"value":1}]` to animate a local horizontal shader mask. This reveals the image, not the shell.
- Join exported shots with timeline_editor.py: circleopen, circleclose, radial, hblur, diagtl and squeezev are available in addition to previous transitions. Rebuild a continuous master audio bed across shot joins instead of retaining muted source audio. Choose a cut or motivated transition rather than using every effect.
