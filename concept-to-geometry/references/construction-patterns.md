# Geometry and art direction patterns

## Reverse engineer the target

Translate the reference into a scale-aware component graph: asset ID, function, silhouette, dimensions, visible joints, neighboring clearances, materials, pivot and level of detail. Mark each feature as modeled geometry, procedural texture, decal, emissive surface or separate movable object. Record assumptions (for example a 0.75 m worktop) and revise against a known scale reference. Do not bake the entire target picture onto a flat plane.

## Hard surfaces, products and architecture

| Object | Construction pattern | Acceptance checks |
|---|---|---|
| Curved desk / console | Extrude a measured curved footprint. Distinct shell, plinth, worktop, beveled trim, replaceable front display and emissive strips | Believable thickness, under-desk space, no floating trim, centered usable screen |
| Room / walls | Modular wall panels, structural columns, baseboards, ceiling trims, glass mullions | Closed seams, matching scale, camera clearance, no reversed normals |
| Rings / rails | Sweep closed profiles along smooth paths. Split fixtures and luminous diffuser surfaces | Smooth highlights, consistent cross section, no self-intersections |
| Screen / monitor | Separate housing, bezel, UV screen, mount, base. Forward-facing screen material | Correct orientation, aspect ratio, no z-fighting, readable replaceable content |
| Product gadget | Start with silhouette and manufacturing seams. Shape chassis, buttons, ports, glass and separate accessories | Accurate proportions, visible seams, usable articulation if needed |
| Fabric / acoustic surfaces | Use geometry for relief visible at close range. Tile texture/normal maps for distant repeated detail | Avoid unnecessary triangles, repeating artifacts and noisy highlights |
| Plant / organic prop | Vary branches and leaves around plausible growth. Instanced foliage or leaf cards if budget requires | No obvious repetition, sensible transparency, grounded plant |

Use bevels that correspond to manufacturing scale rather than arbitrary rounded corners. Apply smooth shading selectively to curves. Maintain hard edges at panel seams. Normals, UVs and material assignments must survive export. Avoid unnecessary triangulation density for flat surfaces. Keep editable source where possible. Repeat objects using instances and reuse shared textures. Document whether the GLB exporter deduplicates shared geometry.

## Materials

Use physically based glTF metallic-roughness where possible: base color (sRGB texture), metallic and roughness (linear), optional normal and occlusion maps, and emissive factors. Metals require a reflection environment in the host. Glass needs correctly configured transparency/transmission and adequate thickness. Host support varies. Use separate luminous geometry and real lights for fixtures. Emission alone does not guarantee light spill or bloom. Calibrate light and exposure using a neutral gray material. Avoid clipping bright screens. Introduce restrained micro-texture, bevel highlights, grounding contact shadows and physically plausible reflections. Do not use neon to conceal flat geometry.

## Virtual studios and creator offices

Separate broadcast set from back-office controls. Organize one environment around seated anchor, standing explainer, product workbench and recording/control zones. No presenter in environment exports unless explicitly requested. Give each hero camera a clear path and room for a separate presenter. Give each screen an addressable material ID and correct UVs, with placeholders replaceable per episode. Maintain scene anchors for seated head/feet, standing presenter, hand interaction targets and product placement, defined in documented units. For Arabic/English layouts, use correct shaping and bidi direction. Render and check actual glyph joining, ordering and line wrapping instead of claiming RTL from alignment alone. Use dummy editorial content clearly marked as illustrative.

## Characters and cartoon assets

Use the same concept-first process with a model sheet: front, side, three-quarter, size chart and expression targets. Design body volumes and coherent anatomy, readable silhouette, appropriate mouth/eyes/hands, and separate hair/clothing where needed. For realistic human models, prefer permitted existing base meshes or skilled topology/sculpt workflow rather than expecting primitives to create photorealistic humans. Do not misrepresent a primitive approximation as a realistic rig. For stylized educational characters prioritize expressive faces, clean silhouette, safe age-appropriate design, consistent scale and reusable expressions. Do not rely on a single camera angle to conceal malformed anatomy.

## Reuse and limits

Source assets should preserve construction parameters, native editable geometry and texture sources. Build new assets independently then instance them into scenes. Avoid destructive joins unless a target runtime requires them and the source remains editable. Fit polygon and texture budgets to target hardware, view distance and animation needs. Record actual counts, not estimates. If available tools cannot realize the approved target, narrow scope and state the visual gap. Do not silently lower the target.
