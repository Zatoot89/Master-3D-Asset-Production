# From a reference to an editable model

## Turn a visual brief into decisions

Identify the hero camera, viewing distance and interaction. Write one sentence describing the subject without style adjectives. Then define the recognizable silhouette, the visual focal point, the secondary rhythm, one repeated material and the largest deliberately quiet area. For a reference image, name the visible features that must survive and the invisible surfaces being inferred. Retain the user's concept art as reference only.

Establish a scale anchor such as a known desktop width or character height. For an orthographic view use the fraction of the anchor's image length to estimate a second dimension in the same plane. Treat perspective views as constraints on ratios and alignment. Solve camera perspective before changing proportions. When the lens is unknown, bracket two plausible camera distances at equal framing and compare converging edges. Label inferred depth.

Record the design in a short table per subject.

| Landmark | Measure | Construction choice | Failure to expose |
|---|---|---|---|
| Outer head | Width relative to total height, eye-line height | Loft continuous sections with controlled curvature | Side or rear flattening |
| Articulation | Center of rotation, travel, minimum gap | Separate child under a named bearing or bone | Shell collision in mid-motion |
| Main display | Aspect, recess, pixel density in the final shot | Thin panel, trim, independent texture | Reversed UV or reflective glare |
| Set | Distance between actor marks, sight lines, camera lane | Named empties and independently replaceable modules | Occluded face or unsafe crop |

## Shape before finish

1. Use a neutral silhouette or clay pass from the approved view and an opposing view. At 128 pixels, check whether the pose and focal feature are readable. A missing silhouette feature usually needs geometry. A missing color boundary often needs only a material region.
2. Draw section loops at changes of curvature and attachment heights. Keep corresponding features on the same loop index. Avoid coincident pole vertices, twisted rings and poles inside a bend. Use subdivision or evenly spaced bevel segments where the highlight changes. Inspect the control cage before increasing density.
3. Check clearances in local coordinates. Transform the child anchor into parent space with the inverse of the parent world matrix. Rotate around the named pivot and inspect at both extremes and the crossing midpoint. Preserve editable curves or modifiers in the master.
4. Assign physical surface roles. Separate soft grip, ceramic shell, coated metal, lens and emissive indicator by roughness and highlight width. Start with broad studio reflections, a fill that reveals recesses and a rim that separates the silhouette. Adjust exposure under a neutral reference before changing albedo.
5. Render a representative section at final pixel density before committing a long animation. Confirm that contacts, eyes and text survive the actual output compression and framing.

## Character and camera decisions

- Establish a floor plane, center of mass, shoulder line, eye line and body landmarks in a neutral pose. Test first contact, maximum reach and recovery. A gesture should have an anticipation, a readable action and a settle. Allow a short hold when the audience needs to read a face or prop.
- Separate eye aim, lids, brows, jaw and mouth shapes. Preserve eyelid contact on the actual eye curvature. Test the mouth closed, smiling, wide, rounded and mid-transition from more than one angle. Keep animated text and screen content replaceable.
- Freeze rigid shell volumes. If the torso ripples in a walk, inspect weight spill, helper-bone influence and nonuniform scale before smoothing. If a heel hovers, measure the actual sole after the rig and export transforms, then address leg reach or ground offset.
- Place an identifiable prop or mark on one side for orientation checks. Stage a clear hand silhouette against the set and leave room for the next action. Avoid crossing the line of action without a deliberate re-establishing view.
- For a modular set, start with actor and prop anchors and camera paths. Build the visible boundary next. Use repeated modules with small intentional changes where the eye will notice. Keep characters out of the set export by default.

## Correct the right layer

| Observed problem | Isolate first | Correction and retest |
|---|---|---|
| Silhouette mismatches only from one view | Perspective, crop, axis and camera height | Match the camera, then alter local section widths |
| Clean front, weak side | Section depth and shape transitions | Inspect side and rear under a moving broad highlight |
| Feet slide | Planted interval in world coordinates | Lock sole targets, solve pelvis travel and rebake |
| Texture vanishes after export | Material path, UV channel, image embedding | Inspect the material bound to the actual primitive and reimport |
| Attractive still, unreadable motion | Overlap, timing, screen travel, cut | Compare contact, anticipation, extreme and in-between frames |
| Different results between engines | Camera, color management, lights, extension support | Isolate a neutral material in both engines before editing geometry |

Record each change as observed defect, likely cause, intervention, matched before/after evidence and remaining gap. Preserve the baseline and reject revisions that damage an approved feature. Stop when all requested conditions are met or a specific missing dependency prevents the next check.
