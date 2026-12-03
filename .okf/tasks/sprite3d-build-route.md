---
type: task
title: 'Rendered sprites: put the BAMs in the build by the chosen route'
description: 'After the user picks Blender-as-optional-build-dependency or committed generated BAMs (sprite3d-build-integration), make the build include the rendered creature BAMs that way, so the pilot scenario no longer needs a manual render or sprite3d.py install.'
status: draft
task_state: open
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

## Goal
- Blender route: `paths.py` finds `blender.exe` (`$DS_BLENDER`), Stage B renders on a change of the render script or figure settings (frame cache keyed by their hash), else reuses the cache; no Blender keeps the DS sprites.
- Committed route: the generated BAMs live in a committed folder (e.g. `art/`), the build copies them to the override, and the render scripts document how to regenerate them.

## Done when
A fresh build shows the pilot's rendered figure, `check_anims` covers it, and the pilot scenario no longer needs `sprite3d.py install`.