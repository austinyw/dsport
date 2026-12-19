---
type: task
title: 'Rendered sprites: kiln-built Athasian gear in place of the CC0 free-gear meshes'
description: 'Build the sword, axe, spear, bow and shield as Athasian items (bone, obsidian, hide, wood; no metal) with blender-kiln''s prop method and swap them into render_sprites.py''s FREE_GEAR one by one, each compared with the CC0 mesh it replaces at game zoom.'
status: draft
task_state: open
parent: sprite3d-kiln-route-choice
priority: 5
size: M
depends_on: []
touches: [tools/blender/kiln_gear.py, tools/blender/render_sprites.py, art/gear3d/]
tags: [art, sprites, blender, needs-quiet]
verify_none: 'art: gear meshes and review renders; the gate still runs both games'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:30:00Z
---

# Kiln-built Athasian gear

**Opened (user, 2026-12-18)**, answer 2 in [sprite3d-kiln-route-choice](/tasks/sprite3d-kiln-route-choice.md): kiln is fine for Athasian items (not for figures).

## Why
The trial's kiln shield ([sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), `build_shield()` in `tools/blender/kiln_trial.py`) shows its boss, rim and studs at game size where the CC0 `Shield_b.glb` reads as a dark plate, and its role pass splits cleanly. The other FREE_GEAR items are generic fantasy meshes (CC0, `art/gear3d/CREDITS.md`), recoloured.

## Do
1. One script, `tools/blender/kiln_gear.py`, one builder per item, by kiln's prop method (`references/` of the blender-kiln plugin: the brief and intent with palette and materials, scripted parts, welded with normals recalculated, review renders): **sword** (bone or obsidian-edged blade), **axe**, **spear**, **bow**, **shield** (from the trial's). Athasian materials only: bone, obsidian, chitin, hide, wood; no metal. Material names follow `free_gear.face_classes` (hard / soft / accent) so FREE_GEAR's role map applies.
2. Real sizes against the figures (the mannequin's hand, 60 px/m), the grip or centre anchor FREE_GEAR expects.
3. Item by item: export to `art/gear3d/` (GLB), point FREE_GEAR at it, render the gear frames, and a sheet per item: CC0 vs kiln at game zoom and x3, plus its role pass. Keep the CC0 file until the kiln one is accepted.
4. Note the cost per item (build and render time) in the Result.

## Done when
The five items are built and swapped in, each with its comparison sheet in `work/review/sprite3d-kiln-athasian-gear/`, and the user is asked whether to switch the blender-kiln plugin and the Blender MCP server off again (route choice answer 5: on only for this task).
