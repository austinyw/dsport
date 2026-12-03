---
type: task
title: 'Rendered sprites in the build: Blender optional, or committed BAMs'
description: 'Make 3D-rendered creature animations part of the normal game build instead of a manual render + sprite3d.py install, deciding whether Blender becomes an optional build dependency or the generated BAMs are committed.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/build_game.py, tools/sprite3d.py, tools/actors.py, tools/paths.py]
tags: [art, sprites, blender, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites in the build: Blender optional, or committed BAMs

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A build includes the rendered creature animations and their avatars.2da rows on its own, and a creature can be switched from its DS sprite to a rendered one by data, not by hand.

## Options (decide with the user)
- **Blender as an optional build dependency** (`paths.py` finds `blender.exe`, e.g. `$DS_BLENDER`): Stage B renders when the figure sources change (cache the frames by a hash of the render script + figure settings), else reuses them; without Blender the build keeps the DS sprites. Render time is small (46 s per figure, 408 frames).
- **Committed generated BAMs** (e.g. `gemrb/override/` or a new `art/` folder): no Blender for users; the render scripts regenerate them. Original art made by us, so no licensing problem with the converted SSI data rule; but binary churn in git.
- Either way: `build_game.py` writes the avatars.2da rows (today `sprite3d.py install` patches a built game) and a table maps which creatures or PC figures use which rendered animation; `check_anims.py` learns TYPE 9.

## Done when
The chosen route is in the build: a fresh build shows a rendered figure for at least the pilot's mapping, `check_anims` covers it, and the pilot scenario no longer needs `sprite3d.py install`.
