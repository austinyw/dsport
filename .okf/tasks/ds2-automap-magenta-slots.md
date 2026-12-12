---
type: task
title: 'Find what fills the magenta slots of DS2 region palettes (D2RG3D automap pictures)'
description: 'D2RG3D''s PAL is magenta in 48..55 and 80..93, and its automap pictures 21625/21626/21650/21651 use 48..55, so the port draws magenta there; find the runtime source of those colours.'
status: draft
task_state: done
verify_none: research only; no tool or build input changed (findings in area-conversion.md and two proposed follow-ups)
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

## Result (2026-12-11)
**DS2 shows these pixels magenta too**, so the port already matches it and `submap_picture` is unchanged. No source fills the slots. Checked in DS2's DSUN.EXE with ndisasm:
- Every DAC writer was checked. `vga_write_palette_range` has 5 callers: 3 write a black 256-entry buffer, 0x68ad1 writes the elevator's region PAL whole, and 0x71fae writes PAL 1002 for the full-screen picture view. The single-entry setter (0x58:0x2a8c) is called by the region fade-in/out and once at boot for slot 0. Port 0x3c8 also appears in the FLI decoder (0x9ad33) and the cycle pump.
- The region fade-in (file 0x8daee) steps all 256 entries toward PAL `[0x140c]` as stored, with no magenta skip.
- Cycles: boot arms 1-5, 6-10, 11-15, 16-23 and 24-31 (0x69cf5). Per-region slot 5 (0x68bee) uses 40..47 for regions 61/62/63, so nothing rotates into 48..55.
- Data: no other PAL chunk exists in any DS2 GFF (RESOURCE.GFF has 1000, 1002 and the 11xxx cinematic palettes). No region tile uses a magenta slot of its PAL (all 20 RGN*.GFF scanned).
- PAL 1000 is magenta in all of 32..95, and every region PAL's magenta lies in 48..95, so the PAL 1000 fallback in `submap_picture` never changes a colour (harmless, left as is).
Follow-ups (proposed): [ds2-palette-cycling](/tasks/ds2-palette-cycling.md) (DS2 areas get no cycles; the tables above), [ds2-automap-magenta-repaint](/tasks/ds2-automap-magenta-repaint.md) (user: keep the original's magenta or repaint it).
