# Master 3D Asset Production · V2.0

A reusable production skill for creating, refining, animating and verifying 3D assets with Blender, glTF/GLB and optional Godot validation.

## Highlights

- Procedural 3D geometry and editable scene handoff.
- GLB structural audits, dimension/material checks and regression comparison.
- Animation clip validation and optional rigid-body motion sampling in Godot.
- Multi-view rendering and re-import checks in Blender.
- 23 deterministic positive and negative regression tests.

## Quick start

```bash
python -m pip install numpy Pillow
python concept-to-geometry/scripts/studio.py doctor
python concept-to-geometry/scripts/test_skill.py
```

## Pip — sample character

![Pip example](examples/pip/Pip.png)

The example contains an editable Blender scene, an animated GLB and a preview render. It demonstrates a three-second greeting with rigid-pivot waving and blinking; it does not demonstrate organic skin deformation.

```bash
blender --background --factory-startup --python-exit-code 1 --python concept-to-geometry/scripts/build_pip.py -- output/pip --hero
python concept-to-geometry/scripts/studio.py review output/pip/Pip.glb output/pip-qa --spec concept-to-geometry/assets/pip.json --motion concept-to-geometry/assets/pip-motion.json --sheet
```

## Skill instructions

See [`concept-to-geometry/SKILL.md`](concept-to-geometry/SKILL.md) and the supporting `references/` directory. External programs such as Blender, Godot and FFmpeg are optional and must be installed separately; missing checks must be marked **NOT TESTED** rather than passed.

## Layout

- `concept-to-geometry/`: skill instructions, scripts, contracts and reference documentation.
- `examples/pip/`: one example in `.blend`, `.glb` and `.png` formats.

## QA boundaries

Structural validation cannot independently establish cinematic quality, watertight topology, organic deformation quality, or production runtime performance. Re-run checks in the target environment.

Version 2.0 · December 2026
