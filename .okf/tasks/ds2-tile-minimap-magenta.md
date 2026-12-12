---
type: task
title: 'Find the source of stray magenta pixels in DS2 minimaps drawn from the tiles'
description: 'Several DS2 minimaps made from the tile map (no automap picture) hold a few magenta pixels (D2RG36 115, D23A11 5, D2RG3A/38/39/3E, D23907 2-5); find whether the tiles really use magenta slots and fix or document it.'
status: draft
task_state: proposed
parent: ds2-automap-magenta-repaint
priority: 8
size: S
touches: [tools/rgn2area.py]
tags: [ds2, ui, palette]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Stray magenta pixels in DS2 tile-drawn minimaps

**Opened (agent, 2026-12-12)** from [ds2-automap-magenta-repaint](/tasks/ds2-automap-magenta-repaint.md).

Counting magenta (252,0,252) pixels in main's `work/ds2/src/areas/*_mini.png` (e2589410) found, besides the automap pictures that task fixed: D2RG36 115, D23A11 5, D2RG3A 5, D23907 2, D2RG38 2, D2RG39 2, D2RG3E 2. These minimaps are drawn from the tiles. The tile canvases also use the magenta slots 48..55 in a few pixels (D2RG3D.png 261, D2RG3E.png 18), though area-conversion.md says "Region tiles never use a magenta slot".

## Plan
- Find which tiles or objects hold those pixels (baked objects, door frames, the minimap's downscale).
- If DS2 shows them magenta too, correct the doc line. If they come from the port (e.g. a sprite drawn with the wrong palette), fix that.

## Justification
A few magenta dots on a map look like a bug, and the doc's claim that tiles never use a magenta slot is wrong for at least D2RG3D/3E.
