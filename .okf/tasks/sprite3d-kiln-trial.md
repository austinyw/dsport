---
type: task
title: 'Rendered sprites: trial blender-kiln as the image-to-model route'
description: 'Use blender-kiln to build the thri-kreen and one gear item from images, feed the results through render_sprites.py, and compare them with the current scripted figures at game size.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [/tasks/sprite3d-kiln-install.md]
touches: [tools/blender/kiln_trial.py]
tags: [art, sprites, blender, needs-quiet]
verify_none: 'art trial: a standalone Blender script (no build input; render_sprites.py is imported, not changed) and review shots; the proof is the shots and stats in work/review/sprite3d-kiln-trial/'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: trial blender-kiln as the image-to-model route

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

**Tools switched off (user, 2026-12-11):** the `blender-kiln` plugin and the user-scope `blender` MCP server were turned off so ordinary sessions and unattended workers stop paying for them on every request. Before starting, ask the user to turn them back on and restart Claude: `claude plugin enable blender-kiln@blender-kiln` and `claude mcp add blender -s user -- uvx mcp-for-blender`.

## Context
- Today every figure is built by script in `tools/blender/render_sprites.py` (MPFB human body; the thri-kreen and gear from primitives, cones and metaballs). Kiln could replace the hand-scripted shapes with better meshes. Details and licence notes: [sprite3d-kiln-install](/tasks/sprite3d-kiln-install.md).
- Image inputs: the thri-kreen miniature photos in [sprite3d-thrikreen-model-rework](/tasks/sprite3d-thrikreen-model-rework.md) are for anatomy, proportions and colour only. Do not rebuild them by measurement or texture from them. Use our own concept sheets from [art-concept-sheets](/tasks/art-concept-sheets.md) when they exist, else DS1's own art or a text description.

## Do
1. Check it runs on this PC: Windows, Blender 5.3, headless.
2. Build the thri-kreen (kiln's default scripted route, then its AI route only through a model whose licence allows our use) and one gear item (a shield or helmet).
3. Import each into the render pipeline: keep the rig contract (the mannequin's leg and upper-arm bone names, so shared sequences still key it), the clown-colour material roles and the signed-off camera. Do not use kiln's own rigging unless it keeps those bone names.
4. Render the stance set and write side-by-side shots (current scripted figure, kiln figure, DS sprite) at game zoom to `work/review/sprite3d-kiln-trial/`.
5. Note the cost per figure (minutes of agent time, render time) and every model and licence used.

## Done when
The shots and cost notes exist, and a short `needs-user` task asks the user whether kiln becomes the route for new figures and gear.

## Blocked (worker, 2026-12-11)
- An unattended worker claimed this task, but the tools it needs are still off: `claude plugin list` shows `blender-kiln@blender-kiln` 3.0.0 `Status: ✘ disabled`, and `claude mcp list` has no `blender` server. No work was started.
- **User:** to run this trial, turn both back on (`claude plugin enable blender-kiln@blender-kiln`, `claude mcp add blender -s user -- uvx mcp-for-blender`), restart Claude, then set `task_state: open` and run it in an interactive session (the plugin costs every request, so you may prefer not to leave it on for unattended workers). Or leave it parked while the tools stay off.

## Tools back on (user, 2026-12-18)
`claude plugin list`: blender-kiln 3.0.0 enabled; `claude mcp list`: `plugin:blender-kiln:kiln-studio` and `blender` (`uvx mcp-for-blender`) both Connected. kiln-studio runs `python3`, which was the Microsoft Store stub; `python3.exe` is now a copy of Python 3.13 in `%LOCALAPPDATA%\Programs\Python\Python313`. Open again, tagged `needs-quiet` (interactive session with Blender open, as the Blocked note says).

## Result (2026-12-18)
**Result (agent, interactive session):** both kiln builds run headless on Blender 5.3 and go through `render_sprites.py` unchanged. New `tools/blender/kiln_trial.py` (modes `kreen`, `shield`, `render`) imports render_sprites, adds `FIGURES['kilnkreen']` and wraps `build_figure`; `--shield GLB` swaps the kiln shield into `FREE_GEAR`. Shots in `work/review/sprite3d-kiln-trial/` (main checkout).
- **Thri-kreen, kiln's creature method** (characters.md "An animated creature"): one skin of 42 metaball volumes made from `thrikreen_parts`' thick chitin/plate pieces, voxel remesh 8 mm, QuadriFlow -> 5,288 faces, 330.6 vertices per deform bone (kiln's floor: 20), built in 2.7 s. It is laid out with the limbs spread (`SPREAD`), weighted to the bone of each vertex's nearest volume (3 smoothing passes, 2 bones max), then moved back to the rig's rest pose by inverting the blended bone transforms. 36 rigid parts stay on their bones: eyes, claws, antennae, mandibles, spurs, belt, strap and 6 new wrist/ankle bands from the user's sheet (`ds1_00291_thrikreen_*.jpg`). Because the skin sits on THRI_BONES' own joints, the walk and attack bend it with no tear (`compare_x3.png`), which the Pixal3D meshes could not do ([sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md)).
- **What the player would notice**: at game zoom (`compare_game_zoom.png`) the kiln figure is nearly the scripted one: a smoother body with no seams between parts, the same silhouette and poses, plus grey bands at the wrists and ankles; the role pass splits cleanly (skin, minor plates, metal eyes and bands, major strap, leather belt). Left: a crumpled patch on the thorax where the 50-degree shoulder spread is unposed (a few pixels at game zoom).
- **Shield, kiln's prop method**: 5 separate parts, 4,428 tris (hide-over-wood board, bone rim and boss, 8 obsidian studs, grip), materials named for `free_gear.face_classes` (hard bone, soft wood, accent obsidian), fitted into the GEAR placeholder like the CC0 one. `shield_compare_*.png`: the CC0 `Shield_b.glb` reads as a dark plate; the kiln one shows its boss, rim and studs, and its role pass splits leather / minor / metal.
- **Review rounds** (kiln's look step via its `tools/review_renders.py`, matcap + colour): thri-kreen round 1 found limbs about twice too thick and ringed (stepped capsules, stiffness 2), thorax bands like tyres, blocky plate colour; fixed by stiffness 6, one capsule per segment and a 6 mm plate margin. Shield round 1 found the board's normals inverted; fixed by weld + recalc normals (kiln rule 10). Deviation: kiln wants each round read by a fresh subagent and 6 rounds for a character; this session reviewed its own renders (2 rounds each) because subagents are only spawned when the user asks.
- **Kiln findings**: (1) QuadriFlow in Blender 5.3 cancels on this skin at metre scale ("needs to be manifold ... consistent direction") although it is one closed all-quad piece with every directed edge paired; scaled x10 it remeshes (53,012 -> 5,004 faces in the test). Kiln's docs blame missing merge-by-distance, which did not help here. (2) Kiln's `verify_blender.py` passes on 5.3 except one test that writes to a hard-coded `C:\tmp`. (3) The `blender` MCP server's tools load only in a session started after it was added; this session built headless, which kiln allows (rule 2), so Kiln Studio's live view was not used.
- **AI route not run**: kiln's AI route sends the image to the TRELLIS.2 Hugging Face Space (MIT); that uploads the user's sheet to an outside service and has a daily quota, and the local Pixal3D route already covers image-to-3D for these sheets. Left for the user's choice in the follow-up.
- **Cost**: build 2.7 s (thri-kreen), 0.4 s (shield); render 27 s kiln vs 26 s scripted (272 frames + role pass, stand/walk/attack), shield 33 s vs 30 s (352 frames). Agent time: about 45 minutes for the first figure and item including the two fixes above; a further figure reusing kiln_trial.py's method is mostly writing its volume list. Licences: everything scripted in this session, no outside asset or model.
- Follow-up: [sprite3d-kiln-route-choice](/tasks/sprite3d-kiln-route-choice.md) (needs-user).
