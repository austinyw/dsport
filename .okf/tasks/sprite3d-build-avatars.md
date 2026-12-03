---
type: task
title: 'Rendered sprites: build writes avatars.2da rows from a mapping table; check_anims learns TYPE 9'
description: 'Route-independent part of putting 3D-rendered animations in the build: a data table maps creatures or PC figures to rendered animations, build_game.py writes their avatars.2da rows (instead of sprite3d.py install patching a built game), and check_anims.py checks TYPE 9 animations.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/build_game.py, tools/sprite3d.py, tools/actors.py, tools/check_anims.py]
tags: [art, sprites, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rendered sprites: build writes avatars.2da rows from a mapping table; check_anims learns TYPE 9

Split from [sprite3d-build-integration](/tasks/sprite3d-build-integration.md) (the part that does not wait for the Blender-or-committed-BAMs choice).

## Goal
- A data table (next to the other build data) lists which creatures or PC figures use which rendered animation (resref prefix, avatars.2da settings).
- `build_game.py` writes those avatars.2da rows itself (move the patch logic out of `sprite3d.py install`), only for animations whose BAMs are present, so a build without them keeps the DS sprites.
- `check_anims.py` understands TYPE 9 animations (expected BAM names per stance and orientation) and checks the rendered ones.

## Done when
With the pilot BAMs present, a fresh build has the pilot's avatars.2da rows without `sprite3d.py install`, and `check_anims` passes on them; without the BAMs the build is unchanged.