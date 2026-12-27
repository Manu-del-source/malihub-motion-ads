# Motion Canvas workflow

Use the MIT-licensed Motion Canvas engine (https://github.com/motion-canvas/motion-canvas) for original vector motion graphics, kinetic typography, custom easing and timeline choreography. It complements Remotion, Blender and the footage editor.

1. From engines/motion-canvas run npm install, npm run check and npm run build. The Motion Canvas packages are pinned to 3.17.2.
2. Edit src/job.json with the client's brand, accent, hook, feature phrases and CTA. The starter uses three features and approximately 12 seconds; keep copy short and adapt scene choreography per brief. The project metadata sets vertical 1080x1920 at 30 fps.
3. Run npm run dev and open the printed local address in a working browser. Inspect timing and framing in the visual editor. Export a PNG image sequence with the editor; verify the frame count, ordering and start index. See https://motioncanvas.io/docs/rendering/.
4. Encode the sequence with FFmpeg at the same frame rate; adapt the filename pattern and start index to the actual files. Mix original or licensed music and timed sound effects using scripts/audio_studio.py. Use scripts/voice_first.py for verified narration and align animations to phrase marks. Do not mistake a silent graphics build for a finished advertisement.
5. Verify decoded frames, actual duration, typography, audio synchronization and exported streams. 

The starter implements animated scale, position, rotation, opacity, vector shapes and sequential feature-card text. More elaborate masks, spline paths, screenshots, and choreography require custom scene code. The initial dependency installation, TypeScript check and Vite production build passed. The browser binary was missing and the local preview returned no HTTP response, so no rendered MP4 was verified.
