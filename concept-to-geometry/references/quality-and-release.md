# Quality gates and release contract

## Gate checklist

| Gate | Required evidence | Pass criterion |
|---|---|---|
| Concept | Approved or clearly designated target, scale assumptions, asset inventory | Feasible design with intended use and constraints |
| Geometry | Actual mesh export, structural audit, re-import, inspection renders | Finite valid geometry, named parts, sensible dimensions and pivots. No visible unintended holes/clipping |
| Materials | UV and textured close-up renders, PBR definitions | Correct mapped orientation, readable surfaces, acceptable edge/shading detail |
| Assembly | Scene manifest, multiple camera renders | Each asset remains addressable, plausible placement, no blocking camera/presenter positions |
| Visual quality | Side-by-side target and actual render, written gaps and corrections | Meets agreed visual criteria. Otherwise report gap explicitly |
| Animation (if scoped) | Actual clip/pose tests and rendered/decoded playback | Motion correct. No obvious deformation, floating, clipping or synchronization issues |
| Native host (if scoped) | Real Blender/Godot/Three.js import and runtime evidence | Specific version/platform check executed and passed |
| Release | Hashes, complete archive, extraction/re-import smoke test | Complete reproducible handover. No broken paths or missing source |

For every gate, use PASS, FAIL, NOT TESTED or NOT APPLICABLE. A structural audit is a limited smoke test, not a full glTF specification validator. A prettier concept or preview is not a geometry fix. Do not invent a numeric visual score or call a production "10/10" unless an explicit rubric and evidence support it. Report actual shortcomings, render approximations, unavailable tools and decisions made without explicit direction.

## Suggested release layout

```
Project_Vn/
  assets/             # one independently loadable GLB per asset
  scene/              # assembled GLB or native scene and placement config
  source/             # editable native project and/or generator scripts
  textures/           # independent originals and generated maps
  animation/          # clips, rigs, cue/episode files, if applicable
  previews/           # concept(s), actual hero renders, inspection renders, contact sheet
  video/              # encoded tests or final production, when scoped
  manifest.json       # inventory, paths, dimensions, placements, IDs and hashes
  README.md           # exact dependencies, commands, units, host notes
  QA_RESULTS.md       # evidence and limits
```

Include exact output paths and hashes for key files. Use a stable inventory with asset ID, asset type, version, file, origin/pivot, axes, bounds/dimensions, material IDs, dependencies, count of triangles and instances (distinguish unique mesh and placed count), previews and status. Record provenance/license of reused material or assets. Do not include credentials, caches or duplicate temporary outputs. Keep latest five standalone versions accessible. Never overwrite originals or delete historical releases during a new build. A ZIP should contain the release root and all required assets. Test extraction to a temporary directory and verify checksums. For existing project updates, preserve everything unrelated and document changes.

## Evidence-based visual review

Compare matched camera viewpoints and FOV. Compare silhouette and proportions first, then physical details and materials, illumination, readability and composition. Render actual geometry at delivery resolution for hero views. Use contact sheets for bulk review but inspect individual assets at sufficient resolution. Include close-ups of critical parts. If a still uses extra postprocessing, preserve a direct render and label differences. For animation compare key frames, in-between frames and an actual decoded clip.

## Historical worked example: Tech Pulse

A modular news studio evolved from individual geometry to assembly to broadcast production. The V3 handover included 30 standalone models, one complete scene, replaceable display materials, four cameras, local light rig, editable scripts, and a short 1080p60 video. The project's recorded QA reported 31 structural re-imports and 360 distinct decoded video frames. It also recorded that the preview used stylized local shading and some composited reflections. Native Blender/Godot/Three.js playback was not tested and presenter, live news and publication were not implemented. Treat this as an example of versioned development and transparent QA, not as proof of universal photorealism or engine compatibility.


## Build a verified handoff

For a requested ZIP, stage a clean project directory. Add manifest.json with the asset contract described in [toolkit.md](toolkit.md). The optional top-level include list explicitly names the non-model files to ship, such as editable scripts, .blend sources, original textures, review notes and previews. Inspect the list for private content. Every GLB belongs in assets with a unique id, path and acceptance checks. The packer skips unlisted files. Confirm the inventory against the original brief before running it.

```bash
python scripts/package_release.py PROJECT OUTSIDE/Project_v2.zip
```

Use a new destination outside the project tree. The packer adds checksums.json for the listed inputs and geometry.json for restored mesh audits. Keep these two root filenames free. It checks file hashes, archive integrity and re-import of the restored models. It cannot determine whether the artist included every source, permission, camera or texture. Reopen the native master, resolve links without the original build directory, and inspect the actual handoff.

## Regression workflow

1. Keep the last accepted version and write into a new directory. Capture the same view, lens, pose, lights, color transform and image dimensions in both versions.
2. Compare exports with the revision tool, then apply the current contract independently. A deliberate size change may fail a prior tolerance. Explain and record the requirement change before accepting it.
3. Record gate, evidence path, expected value, observed value, status, caveat and next fix. Separate missing tools from failed measurements. Avoid treating a passing file scan as an aesthetic verdict.
4. Keep representative failed cases as regression fixtures when authorized. Use synthetic or generated samples for redistributable tests. Keep them outside client handoffs.

## Stop rules

Deliver after the agreed quality criteria pass, all requested files reopen, and remaining limits are stated. For a blocked target, name the precise blocker, give the best verified artifact and distinguish the unverified claim. Avoid unrelated asset creation, speculative rewrites and endless polish cycles.
