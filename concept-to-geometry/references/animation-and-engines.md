# Animation, rigging and production integration

## Characters and reusable rigs

1. Plan rig before topology finalization. Place joints in anatomical positions. Keep a neutral rest pose and named root, pelvis, spine, head, limbs and fingers as required. Avoid negative scale and ambiguous axes. Use consistent naming for left/right bones and document rig schema.
2. Bind actual skin weights to joints. Normalize weights and inspect deformation at shoulders, elbows, wrists, hips, knees, jaw and fingers. Test poses at neutral, mid-range and extreme angles. Verify no detached vertices or clipping clothing. Keep original rig and meshes. Export baked clips where the target cannot import constraints or IK.
3. Provide actual named clips only when implemented: idle, walk, sit/stand transitions, talk, point, reach, grip, release, and expressions appropriate to scope. Define duration, looping behavior and root motion. Avoid arbitrary repeated gestures. Choose actions that serve the story.
4. Build facial control via named morph targets or facial bones. Design viseme mapping for target language/voice, use timed phoneme data where available, and check against actual recorded audio. Distinguish amplitude-only mouth motion from phoneme-aligned lip-sync. Check Arabic pronunciation and timing with actual playback, not text alone.
5. For object interactions, define hand/prop anchors, contact timing, world-to-local transforms, IK and attach/detach behavior. Check for hovering hands, sliding feet, penetration, sudden prop jumps and gaze direction. Keep prop rigs separate when reusable.

## Scene direction and automated video

Use a deterministic timeline with shot ID, start/end time, camera ID, lens/FOV, easing, presenter clip/pose, screen material bindings, graphics cues, voice/caption intervals, product anchors and transitions. Ensure cuts leave safe margins for lower thirds and separate portrait reframing. Keep episode content data out of the mesh. Build local replaceable texture or video mappings per host. Native glTF does not standardize arbitrary video textures. Mark dynamic screen logic as application code, not baked GLB animation.

For 1080p60, render at the actual frame times when feasible (time = frame index / 60), use consistent exposure and camera units, encode and decode with FFmpeg. Verify resolution, actual frame rate, frame count, duration, audio stream, and playback at several points. Check motion and synchronization visually. If using frame interpolation, repeated frames, or a lower internal resolution, disclose it. No fabricated actual news. Require attributable sources and editorial approval before publication if later building a news pipeline.

## Native engine acceptance

- Blender: import actual GLB, compare world scale/orientation/materials, inspect hierarchy, UVs, rigs, clips and lights. Confirm source remains editable. Save native file only after running and checking it.
- Three.js: load with GLTFLoader using a supported local build. Inspect camera, environment map, tone mapping, color spaces, alpha, KHR extensions, lights, texture updates, animation mixer and viewport. Test target browser/device with an actual screenshot and playback evidence. A source HTML file alone is not evidence.
- Godot: import into the actual project/version. Inspect scene tree, resource bindings, materials, animation player, skeleton retargeting and scale. Test input and camera at intended hardware.
- General: Blender Z-up versus glTF Y-up and engine forward conventions differ. Test with an asymmetric orientation marker. Confirm meters, up axis, pivot, transform matrix, negative scale, UV orientation, normals, materials, skinning, and animated transforms. Do not assume preview-specific shadow, bloom, reflection or compositing effects are portable.

## Performance

Distinguish offline video rendering from real-time interactive rendering. Record machine, renderer, settings, resolution, actual timing and target hardware. Measure FPS/frame times and memory in the target application. Use instancing, LODs, culling, texture optimization and sensible light limits if necessary. Report a performance target separately from measured results.

## Reproducible rigid motion checks

Adapt [pip-motion.json](../assets/pip-motion.json). Run `python scripts/studio.py review MODEL.glb NEW_FOLDER --motion MOTION.json`. This invokes a headless Godot process, imports the actual GLB, finds the named clip and samples its transforms from zero through the endpoint.

| Key | Interpretation |
|---|---|
| clip, duration_s, fps | Exact clip name, expected length in seconds, sampling rate |
| moving_node | Unique pivot or mesh that must translate or rotate |
| min_travel_m, min_rotation_deg | Minimum peak displacement from the first sample and angular change relative to that sample |
| planted | Unique rigid mesh names expected to stay planted throughout this clip |
| ground_y_m, tolerance_m | Ground coordinate and allowed error in meters |
| contact_band_m, min_support_area_m2 | Thickness of the accepted contact band and minimum projected sole area. Set a positive area to reject point contacts |
| loop | Check mesh transforms at both endpoints when true |

Use rigid soles with clean, non-overlapping triangles. The probe tracks each sole origin and the lowest world vertex. It adds the projected area of triangles whose three vertices all fall within the specified band around the ground. Overlapping or double-faced geometry can overcount area. A positive area is evidence of support geometry, not a balance simulation. It does not track actual skin vertices, collisions, rolling feet, local shape changes or intermittent contact. Endpoint matching alone cannot establish smooth velocity. For a walk, split the measurement into left and right stance intervals. Track evaluated heel and toe vertices independently.

## Action and handoff recipe

1. Plan beats in seconds. For a shot, store the camera ID, lens and aim, visible actors, action clip with in/out times, hand or contact anchor, prop parent, dialogue, expression and screen cue. Make all cues addressable by ID.
2. For a prop handoff compute the prop world matrix immediately before the switch. At the switch, set the new child matrix to the inverse receiver-anchor world matrix multiplied by that saved prop matrix. Key the transition and check the two surrounding frames. Keep a single authoritative prop instance.
3. Measure planted drift as the maximum horizontal displacement from the start of each contact. Measure floor error separately using the world sole height relative to the floor. For sloped ground project onto the support surface normal. Inspect limits at normal speed and in slow motion. Do not constrain the swing foot.
4. On a loop, inspect the last encoded frame, the shared endpoint and the first two frames. Match world position, orientation, scale and velocity. Skip the duplicate endpoint during encoding. Use shortest-path rotations.
5. For dialogue, record whether the drive signal is viseme timing, phonemes, timed manual shapes or an amplitude envelope. Verify audible/video offsets at the first word, midpoint and last word. Check consonant closures and Arabic labial or rounded sounds where applicable. Keep subtitles as editable Unicode text.
6. For delivery run `python scripts/check_video.py OUTPUT.mp4 --width 1920 --height 1080 --fps 60 --frames N --require-motion --out video-check.json`. Add `--require-audio` for voiced work. Fractional rates use a fraction such as 30000/1001. Decoded pixel differences may come from noise. Verify intended movement and synchronization separately.
