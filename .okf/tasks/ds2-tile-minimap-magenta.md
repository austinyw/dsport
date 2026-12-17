---
type: task
title: 'Find the source of stray magenta pixels in DS2 minimaps drawn from the tiles'
description: 'Several DS2 minimaps made from the tile map (no automap picture) hold a few magenta pixels (D2RG36 115, D23A11 5, D2RG3A/38/39/3E, D23907 2-5); find whether the tiles really use magenta slots and fix or document it.'
status: draft
task_state: done
parent: ds2-automap-magenta-repaint
priority: 8
size: S
touches: [tools/rgn2area.py]
verify_none: investigation and doc only; no tool, game data or scenario changes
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

## Result
Done (doc only, no code change). Every stray magenta pixel comes from baked **object sprites**, never from tiles: rendering each DS2 region with tiles only gives 0 pixels in a magenta PAL slot in all 11 regions whose PAL has magenta. With objects baked, the count is 0x32 1, 0x36 115, 0x38 3, 0x39 2, 0x3a 5, 0x3d 29, 0x3e 2 (scratch `build/mag.py`, `build/mag2.py`: render_indexed with and without objects, one object at a time). The objects are OJFF BMPs shared between regions, which use a slot that is magenta in this region's PAL: BMP 652 (slot 57, 19 px, 6 placements in D2RG36), 2794 (51, 1 px, D2RG36), 2655 (93, 2 px, D2RG38/39), 951 (49, 1 px, D2RG38), 1075 (68..71, 5 px, D2RG3A), 3549/3550 (55, 20+9 px, D2RG3D), 3911 (52, 1 px, 2 placements in D2RG3E), 2375 (70, 1 px, D2RG32). All are visible (none is overdrawn). This matches the counts: D2RG36 minimap 115 = 6x19+1; D2RG3D.png 261 = 29 x 3x3 (SCALE), D2RG3E.png 18 = 2 x 9.
DS2 shows them magenta too. DS2 draws objects with the live DAC, which holds the region PAL as stored. ds2-automap-magenta-slots found no writer for those slots, and its per-region cycles (48..52 for 55, 40..47 for 61-63, 56..63 for 58, 32..36 for 60) cover none of the slots above (0x3a = 58 uses 68..71, outside 56..63). No DS2 capture of these regions exists to confirm it on screen. The "Region tiles never use a magenta slot" line in area-conversion.md stays true; it now also lists the objects. Whether the port should repaint these few pixels (as ds2-automap-magenta-repaint did for the pictures) is for the user: proposed [ds2-object-magenta-repaint](/tasks/ds2-object-magenta-repaint.md).
