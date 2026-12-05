---
type: task
title: 'Rendered sprites: put the BAMs in the build by the chosen route'
description: 'After the user picks Blender-as-optional-build-dependency or committed generated BAMs (sprite3d-build-integration), make the build include the rendered creature BAMs that way, so the pilot scenario no longer needs a manual render or sprite3d.py install.'
status: draft
task_state: needs-user
priority: 5
size: M
depends_on: [/tasks/sprite3d-build-integration.md, /tasks/sprite3d-build-avatars.md]
touches: [tools/build_game.py, tools/sprite3d.py, tools/paths.py]
tags: [art, sprites, blender, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rendered sprites: put the BAMs in the build by the chosen route

Waits for the user's choice in [sprite3d-build-integration](/tasks/sprite3d-build-integration.md); builds on [sprite3d-build-avatars](/tasks/sprite3d-build-avatars.md).

## Route chosen (user, 2026-12-03)
Committed BAMs, once the figures are final: no Blender in a user install. Until then nothing is committed (the figures still change). When the user calls a figure final: put its BAMs in a committed folder (e.g. `art/sprite3d/`), point `paths.SPRITE3D` at it, and drop the Blender route below.

## Goal
- Blender route: `paths.py` finds `blender.exe` (`$DS_BLENDER`), Stage B renders on a change of the render script or figure settings (frame cache keyed by their hash), else reuses the cache; no Blender keeps the DS sprites.
- Committed route: the generated BAMs live in a committed folder (e.g. `art/`), the build copies them to the override, and the render scripts document how to regenerate them.

## Done when
A fresh build shows the pilot's rendered figure, `check_anims` covers it, and the pilot scenario no longer needs `sprite3d.py install`.
## From sprite3d-build-avatars (2026-12-03)
The build already adds every `gemrb/sprite3d.json` entry whose BAMs are in `paths.SPRITE3D` (`$DS_SPRITE3D`, default `<OUT>/sprite3d/bam`): this task only has to put the BAMs there (committed route: point `SPRITE3D` at the committed folder; Blender route: render + `sprite3d.bam` into it before `compile_game`).

Set needs-user (2026-12-05, no more "later" tasks): waits for the user to call a rendered figure final (route chosen: committed BAMs).
