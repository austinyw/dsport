---
type: task
title: 'DS1 areas: the canyon/cliff edge pieces are drawn upside down'
description: 'The rim pieces along canyon and cliff edges in DS1 areas (seen on D1RG02) are still upside down after image-orientation-by-encoding; find which chunk type they come from, flip it by the right rule, and prove it with a before/after shot.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/dsimg.py, tools/region.py, tools/rgn2area.py]
tags: [ds1, art, areas, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 areas: the canyon/cliff edge pieces are drawn upside down

**Opened (user, 2026-12-11):** looking at the SDXL trial of a D1RG02 crop (`build/art-trial/sdxl_output.png`, made from `work/ds1/merged/areas/D1RG02.png`): "the edges of the canyon are STILL upside-down".

## Context
- [image-orientation-by-encoding](/tasks/image-orientation-by-encoding.md) (done) set the rule: an RLE frame is flipped unless its chunk is TILE or WALL. It kept TILE and DS1 WALL unflipped because "the built areas look right, and the user reports walls fine", and planned to "confirm tiles with one oriented tile in the shot". The canyon rims were not checked on their own, and the user says they are wrong.
- The rims are the ochre striated pieces with a ragged edge along the dark-brown cliff blocks (D1RG02 around native pixel (1050, 620), in the 3x merged PNG around (3160, 1860)). They may be WALL frames, TILE frames, or region objects (`region._blit_obj`), each with its own path.

## Do
- Find which chunk and draw path the rim pieces come from (`rgn2area` / `region.py`), and check one rim frame by eye against how DS1 draws it (a DS1 screenshot or the game's own logic). Light comes from the upper left, and only the south faces of cliffs show (sprite3d-camera-angle).
- Fix the orientation for that kind only, rebuild, and check other areas with cliffs (at least D1RG03 and one city area) for regressions.
- A before/after shot of the same spot for the user; a scenario or a check in `check_anims`-style tooling if one fits (e.g. a test that a known rim frame is drawn the right way up).

## Done when
The user agrees the rims are the right way up on the shot, the build is rebuilt, and the gate passes.
