# Command reference

Use Python 3.10+ from the skill directory or resolve each script to its absolute path. Put all outputs in a new project folder outside the skill. Example paths below are relative to that working directory. Replace them with absolute project paths in production.

## Pick the lightest working path

| Need | Runtime | Scope |
|---|---|---|
| Discover installed programs | Python standard library | `python scripts/studio.py doctor` |
| Build display | Python + Pillow | Procedural GLB with embedded PNG |
| Inspect binary and compare versions | Python + NumPy | Offline glTF triangle profile |
| Reopen files | Blender 4.3 or compatible on PATH or via BLENDER, alternatively trimesh | Default auto prefers Blender |
| Render inspection views | Blender Cycles, or a working VTK offscreen context | Pillow is also required for a sheet |
| Sample rigid clips | Godot 4 with GLTFDocument and headless support | Evaluated runtime transforms |
| Verify encoded video | FFmpeg + FFprobe | Full stream decode and hashes |

Use `python scripts/test_skill.py` for deterministic positive and negative controls. Missing optional programs affect only the corresponding claims. The tests exercise the Python profile. They cannot prove a working native host.

## One end-to-end animation example

Use default dimensions for the supplied contract. Run the builder in a separate clean process. It clears its own scene. A fresh output folder avoids replacing previous work.

```bash
blender --background --factory-startup --python-exit-code 1 --python scripts/build_pip.py -- PROJECT/pip --hero --width 1400 --height 1400 --samples 144
python scripts/studio.py review PROJECT/pip/Pip.glb PROJECT/qa --spec assets/pip.json --motion assets/pip-motion.json --sheet --frame 48 --strict
```

The first command saves the editable scene, the isolated model with a three-second Greeting clip, and a native render. Omit `--hero` for a quick build. Change `--accent FF6824` or `--scale 0.14` for variants. Recalculate expected positions and movement from intentional scale changes. The clip has frames 0–180 inclusive at 60 fps for checking closure. Encode 0–179 for a looping movie. The second command produces geometry.json, godot.json, views.png and review.json. Omit `--motion` when Godot is unavailable and state the runtime gap.

## Inspect a different asset

- First determine if the brief is build, review or repair. Keep a supplied file intact. Audit its actual bytes before native import.
- For one file run `python scripts/studio.py review MODEL.glb NEW_FOLDER --sheet --size 640 --samples 24`. Add `--spec SPEC.json` for a measured contract. The output directory must be new.
- For a single pose run `python scripts/render_glb_preview.py MODEL.glb OUT.png --view side --frame 30 --fps 60`. Views include hero, front, side, left, back, top and sheet. These cameras fit the evaluated mesh bounds, so use a fixed camera for quantitative shape comparison. VTK supports static hero, front, side and back views only. Use `--backend vtk` only with working offscreen graphics.
- Compare revisions with `python scripts/studio.py compare OLD.glb NEW.glb --tolerance-m 0.001 --growth-pct 10 --out delta.json`. Defaults are a 1 mm rest-bounds tolerance and 10% placed triangle growth. These are configurable review thresholds. Retimed clips, missing names and reduced skin count also fail. Equal dimensions do not establish equal shape or texture.
- For a batch run `python scripts/audit_glb.py PROJECT --spec PROJECT/manifest.json --expected-count 5 --require-reimport --out QA/geometry.json`. A directory spec must list exactly the GLB paths present. Include assembled scenes if present. Use `--backend blender` or `--backend trimesh` to require that importer. Any failed requested check returns a nonzero exit.
- Use `python scripts/build_reference_asset.py PROJECT/assets --width 0.60` to exercise a replaceable screen. Supply `--image ART.png` for 16:9 content. The generated monitor_spec.json matches the chosen width. The project-wide template assumes the default width and the assets/ subfolder.

## Understand contract fields

Use one asset object or an object with an assets list. Give every entry a unique id and a relative file with a .glb extension. Use forward slashes. Add only applicable checks. A contract containing no measurable criteria fails.

| Field | Meaning |
|---|---|
| parts, materials | Each listed name must resolve uniquely among active nodes or declared materials |
| dimensions_m_xyz, tolerance_m | Undeformed world bounds in glTF XYZ and absolute tolerance in meters |
| ground_y_m, origins_m | Minimum Y of the complete model and selected node origins in world meters |
| max_bytes, max_materials | File and material budgets |
| max_unique_triangles, max_placed_triangles, max_degenerate_triangles | Stored triangle count, default scene count with repeated instances, exact zero-area count |
| screen | Single frontal planar primitive with a named material, mapped base color, unmirrored raw UVs and aspect ratio |
| clips, require_skin | Named animation list with optional duration_s and presence of active skin binding |

Project descriptions, target engines, placement intentions and aesthetic criteria are review notes. Enforce them with direct evidence. Do not interpret unrecognized keys as tests. Strict mode fails on warnings, including the need for evaluated deforming bounds.

## Limits and failure recovery

- Expect embedded BIN geometry, core triangle primitives and a default or first scene. Preserve compressed masters and audit an expanded copy for Draco, meshopt, GPU instancing, quantized geometry or animation pointers. Flag any untested production encoding separately.
- Treat sparse data, skinned positions, morph deformation, normalized weights and material extensions carefully. The parser checks ranges, references, finite values and core animation consistency. It does not evaluate deformation or guarantee texture decoding, every extension, manifold topology or absence of intersections. Use the official glTF validator if available.
- Use `--motion` only for a rigid object clip. See [animation-and-engines.md](animation-and-engines.md) for the contract and contact limits. Use DCC bone and vertex measurements for deformation.
- A failed gate should produce a small reproduction, defect location, correction and retest. Keep both results when comparing versions. Do not relax a tolerance solely to obtain a pass.
