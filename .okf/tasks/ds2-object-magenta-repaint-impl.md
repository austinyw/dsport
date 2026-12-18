---
type: task
title: 'Repaint magenta-slot pixels of DS2 object sprites when baking area backgrounds'
description: 'If the user chooses "repaint" in ds2-object-magenta-repaint: remap object-sprite pixels that fall in a magenta slot of the region PAL to the nearest non-magenta colour while baking, so the TIS, minimaps and doors canvas no longer show magenta dots.'
status: draft
task_state: proposed
parent: ds2-object-magenta-repaint
priority: 9
size: S
touches: [tools/rgn2area.py, tools/region.py]
tags: [ds2, palette]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Repaint magenta object pixels in DS2 areas

Only do this if the user answers "repaint" in [ds2-object-magenta-repaint](/tasks/ds2-object-magenta-repaint.md).

## Work
- In the object bake (`Region._blit_obj` / `rgn2area.convert`), map each sprite pixel whose index is a magenta slot of the region PAL (e.g. slot 57 in D2RG36, slot 55 in D2RG3D) to the nearest non-magenta colour of that PAL. Take the target colour from the sprite's colour in a region PAL that defines the slot, when one exists.
- Affected sprites: BMP 652, 2794, 2655, 951, 1075, 3549/3550, 3911, 2375 (list in [Area conversion](/conversion/area-conversion.md), DS2 sub-area maps). Note the change there.
- Scenario: in the affected areas (D2RG36, D2RG3D, D2RG3A, D2RG38/39/3E/32) the area TIS and minimap have no pure-magenta pixel left; `base_fails` on main.

## Justification
A bright magenta dot on a building looks like a bug to players, even though DS2 shows it too.
