---
type: task
title: 'Rendered sprites: does kiln''s scripted route become the way figures and gear are built?'
description: 'The kiln trial built a one-skin thri-kreen on the existing rig and an Athasian shield; the user decides whether new figures and gear use this route, the plain scripted parts, or the Pixal3D image route.'
status: draft
task_state: done
parent: sprite3d-kiln-trial
priority: 6
size: XS
depends_on: []
touches: []
tags: [art, sprites, blender]
verify_none: 'a decision only'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T22:00:00Z
---

# Does kiln's route become the way figures and gear are built?

**Opened (agent, 2026-12-18)** by [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), whose "Done when" asks for this question.

## Look at
`work/review/sprite3d-kiln-trial/` (main checkout):
- `compare_game_zoom.png` and `compare_x3.png`: the thri-kreen, scripted parts vs kiln's one skin, stand in 8 directions, walk and attack, with DS1's sprite at left.
- `shield_compare_game_zoom.png` and `shield_compare_x3.png`: the CC0 shield in use now vs the kiln shield.
- `kreen/review/r1_*.png`, `shield/review/r1_*.png`: kiln's close-up review renders.

## Questions
1. **Figures**: build new figures as kiln does (one metaball skin on our rig, thin hard bits as rigid parts), keep plain scripted parts, or use the Pixal3D image route ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md) decides how sheets become models)? At game zoom the kiln thri-kreen is close to the scripted one: smoother, no seams, wrist/ankle bands added.
2. **Gear**: replace the CC0 free-gear meshes (art/gear3d) with kiln-built Athasian items (bone, obsidian, hide, no metal), item by item?
3. **The kiln thri-kreen itself**: use it for the PC thri-kreen's frames in place of the scripted one?
4. **AI route**: try kiln's TRELLIS.2 route? It uploads the turnaround sheet to a Hugging Face Space (MIT, free daily quota); the local Pixal3D route already does image-to-3D.
5. **Plugin cost**: keep blender-kiln and the blender MCP server on (every session and worker pays for them), or switch them off again until the next kiln task?

Answers become tasks (or none); a "yes" to 1 or 3 means render_sprites.py takes the kilnkreen figure from kiln_trial.py into its own FIGURES.

**User (2026-12-18):** not sure about the first route (the kiln remake of the scripted figure); asked for the second test, kiln building from the turnaround sheet: [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md).

**Second test result (agent, 2026-12-18)**, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md): kiln built the thri-kreen from the stocky sheet's measured views (one skin, 48 rigid parts, the sheet's joints and palette, two scored correction rounds). Look at `work/review/sprite3d-kiln-sheet-fidelity/compare_game_zoom.png`, `compare_x3.png` and `round2_vs_sheet.png`. The silhouette matches the sheet at IoU 0.68-0.77, but the surface is smooth rubbery volumes, not the painting's angular plated chitin (a quarter of its texture detail), and at game zoom it reads as a squat, hunched beetle-man with the back shell hiding the head in south-facing frames. Getting the painting's look from this route would need hard-surface plate shells or painted textures on top; that is a new step, not kiln's method. Its walk slips a little more than the scripted figure's (mean 38.8 vs 28.8 mm per frame, max about 4 px).

## User answer (2026-12-18)
1. **Figures**: kiln is not good enough; stop using it for figure models. Figures come from the sheet pipeline ([sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md)) or stay scripted.
2. **Gear**: kiln is fine for Athasian items: [sprite3d-kiln-athasian-gear](/tasks/sprite3d-kiln-athasian-gear.md).
3. **The kiln thri-kreen**: no; the scripted figure stays (so kiln_trial.py's ellipsoid sizing bug, noted in sprite3d-kiln-sheet-fidelity, needs no fix).
4. **AI route**: no; image-to-3D stays local only (no TRELLIS.2 Space, no upload of the sheets).
5. **Plugin**: blender-kiln and the Blender MCP server stay on for the gear task (2), then off.


**Exception (user, 2026-12-19):** kiln 2, the sheet-built thri-kreen, is kept as the game's thri-kreen after comparing with BG2 sprites at game size (surface smoothness matters less there than lighting, texture and silhouette): [sprite3d-thrikreen-kiln2-adopt](/tasks/sprite3d-thrikreen-kiln2-adopt.md). Answer 1 otherwise stands: no new kiln figures.
