---
type: task
title: 'Find what fills the magenta slots of DS2 region palettes (D2RG3D automap pictures)'
description: 'D2RG3D''s PAL is magenta in 48..55 and 80..93, and its automap pictures 21625/21626/21650/21651 use 48..55, so the port draws magenta there; find the runtime source of those colours.'
status: draft
task_state: proposed
priority: 8
size: S
parent: ds2-automap-capture-check
touches: [tools/build_ds2.py]
tags: [ds2, areas, ui, palette]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Find what fills the magenta slots of DS2 region palettes

**Opened (agent, 2026-12-10)** from [ds2-automap-capture-check](/tasks/ds2-automap-capture-check.md).

DS2's automap draws with the live palette, which equals the region PAL in 32..254 (D2RG32 captures). RGN03D.GFF's PAL 61 holds magenta (252,0,252) in 48..55 and 80..93; its pictures 21625, 21626, 21650 and 21651 use 48..55, and PAL 1000 is magenta there too, so `submap_picture` draws those pixels magenta. D2RG32's PAL also has magenta in 67..71 and 91..94, and the live palette kept magenta there (unused slots). Either DS2 fills these slots at runtime (palette cycling, a second PAL, the previous region's colours) or the pictures really show magenta.

## Do
- Look for the palette loader / cycling code in DSUN.EXE, or a DOSBox capture of the automap in D2RG3D (the user's).
- Fill the slots in `submap_picture` (and the area tiles, if they use them) from that source.

## Justification
Four automap pictures would show magenta blotches in the port.
