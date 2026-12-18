---
type: task
title: 'Decide: keep or repaint the magenta pixels of DS2 object sprites baked into area backgrounds'
description: 'Nine shared OJFF sprites use a palette slot that is magenta in the region they sit in (D2RG36 115 px, D2RG3D 29, D2RG3A 5, D2RG38/39/3E/32 1-3); DS2 shows them magenta too. The user decides whether the port keeps or repaints them.'
status: draft
task_state: done
parent: ds2-tile-minimap-magenta
priority: 9
size: S
touches: [tools/rgn2area.py, tools/region.py]
tags: [ds2, palette, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Keep or repaint magenta object pixels in DS2 areas

**Opened (agent, 2026-12-12)** from [ds2-tile-minimap-magenta](/tasks/ds2-tile-minimap-magenta.md).

That task found that the stray magenta dots in DS2 areas and minimaps come from baked object sprites shared between regions: BMP 652 (slot 57, 19 px x 6 in D2RG36), 2794, 2655, 951, 1075, 3549/3550 (slot 55, 29 px in D2RG3D), 3911, 2375. The full list is in [Area conversion](/conversion/area-conversion.md), DS2 sub-area maps. DS2 draws them with the same region PAL, so it shows them magenta too (no capture of these regions exists).

## Question for the user
Keep them (faithful), or repaint? The way to repaint would be: when baking an object (`Region._blit_obj` / `rgn2area.convert`), map each pixel in a magenta slot of the region PAL to the nearest non-magenta colour of the region PAL (by the sprite's own colours in a region where the slot is defined, e.g. the region PAL that does define slot 57). The TIS, the minimaps and the doors canvas all follow from the baked background.

## Justification
A dot of bright magenta on a building or prop looks like a bug to a player, even though DS2 has it. The fix is small, but whether to keep the original is the user's call, as it was for the automap pictures.

## Open question (worker, 2026-12-17)
A worker claimed this task after the bulk promotion of 2026-12-14 (`62d24c20`), but no answer is recorded here, in the commit, or in the knowledge base (`kb.py magenta faithful repaint palette slot` finds no prior keep/repaint decision for sprite pixels). Nothing was changed in `tools/`.

Please answer one of:
- **Keep** (faithful to DS2): close this task as done with "keep"; the proposed [ds2-object-magenta-repaint-impl](/tasks/ds2-object-magenta-repaint-impl.md) is dropped.
- **Repaint**: promote [ds2-object-magenta-repaint-impl](/tasks/ds2-object-magenta-repaint-impl.md) (the remap in the bake step, with a scenario that checks no magenta-slot pixel is left in the affected areas' TIS), and close this task.

## Answer (user, 2026-12-17)
- Repaint. [ds2-object-magenta-repaint-impl](/tasks/ds2-object-magenta-repaint-impl.md) promoted to open.
