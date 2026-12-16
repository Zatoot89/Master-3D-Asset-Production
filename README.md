# Master 3D Asset Production · V2.0

**Production-oriented AI skill for designing, constructing, animating, inspecting and releasing editable 3D assets.** Built around Blender, Python and glTF/GLB with optional Godot animation checks.

## Download the complete skill

**[Concept-to-Geometry 2.0 — complete ZIP](releases/Concept-to-Geometry-2.0.zip)** — the authoritative V2.0 distribution with all 24 files: the skill definition, build and QA scripts, references, asset contracts and agent metadata.

The [main skill instructions](concept-to-geometry/SKILL.md) are also browsable directly in this repository. **All 24 skill files are also browsable directly in `concept-to-geometry/`**, including scripts, tests and reference guides. The ZIP is a ready-to-install copy.

## Capabilities

- **Production workflow:** turn a brief into a scale-aware, editable Blender scene and a separately optimized GLB export.
- **Geometric QA:** validate mesh indices, bounds, named parts, materials, texture orientation, triangle counts, clip definitions and configured budgets.
- **Animation verification:** inspect named clips, evaluate rigid contact and foot sliding with optional native Godot sampling.
- **Visual review:** render multi-angle inspection views and verify Blender re-import.
- **Regression protection:** compare source revisions and run 23 deterministic positive/negative automated tests.
- **Honest evidence:** report PASS / FAIL / NOT TESTED / NOT APPLICABLE independently for each gate.

## Quick start

Clone the repository or download and extract the ZIP into a separate working directory. Python 3.10+, NumPy and Pillow are needed for portable testing; Blender 4.3+, Godot 4 and FFmpeg/FFprobe are optional for their respective tasks.

```bash
python -m pip install numpy Pillow
python concept-to-geometry/scripts/studio.py doctor
python concept-to-geometry/scripts/test_skill.py
```

To rebuild the supplied Pip robot using Blender:

```bash
blender --background --factory-startup --python-exit-code 1 --python concept-to-geometry/scripts/build_pip.py -- output/pip --hero
python concept-to-geometry/scripts/studio.py review output/pip/Pip.glb output/pip-qa --spec concept-to-geometry/assets/pip.json --motion concept-to-geometry/assets/pip-motion.json --sheet
```

Run these commands from the repository root or from a directory containing the extracted skill. Optional host checks require the corresponding programs to be installed locally.

## Example — Pip animated character

![Pip example render](examples/pip/Pip.png)

A stylized robot example with a three-second greeting animation: rigid waving and blinking, plus grounded soles. Previous checks reported **105,832 triangles**, seven animation channels and 181 sampled motion poses; these are example-specific measurements, not universal guarantees.

- [Animated GLB](examples/pip/Pip.glb)
- [Editable Blender scene](examples/pip/Pip.blend)
- [Preview render](examples/pip/Pip.png)

## Repository layout

| Location | Contents |
|---|---|
| `README.md` | Overview, prerequisites and quick start |
| `concept-to-geometry/SKILL.md` | The main skill instructions |
| `concept-to-geometry/assets/` | Example measurement and animation contracts |
| `concept-to-geometry/agents/` | Agent metadata |
| `concept-to-geometry/scripts/` | Auditing, building, rendering and regression tests |
| `concept-to-geometry/references/` | Construction, animation, art direction and release guidance |
| `releases/Concept-to-Geometry-2.0.zip` | Ready-to-install ZIP of the complete skill |
| `examples/pip/` | Editable scene, animated GLB and still render |

## Verification and limitations

23 Python regression tests previously passed on the extracted V2.0 distribution. Blender and Godot native integration require the target runtime. A passed structural or rigid-motion audit alone cannot demonstrate cinematic fidelity, watertight topology, accurate soft-body/skin deformation or runtime frame rate. Preserve the original master and repeat quality checks for each significant revision.

## Suggested GitHub About description

> AI-assisted 3D asset production skill for Blender and GLB: procedural geometry, animation, foot-contact validation, visual QA and reproducible releases.

**Version:** 2.0 · December 2026
