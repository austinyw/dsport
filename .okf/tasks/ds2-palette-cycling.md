---
type: task
title: 'DS2 background palette cycling (boot 1..31 and the per-region slot 5)'
description: 'rgn2area gives DS2 areas no palette cycles (DS1 only); DSUN.EXE arms five boot cycles in 1..31 and a per-region cycle for regions 55, 58, 60, 61, 62, 63.'
status: draft
task_state: done
parent: ds2-automap-magenta-slots
priority: 8
size: S
touches: [tools/sprites.py, tools/rgn2area.py, tools/actors.py]
verify: [ds2_region_palette_cycle]
tags: [ds2, art, palette]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 background palette cycling

**Opened (agent, 2026-12-11)** from [ds2-automap-magenta-slots](/tasks/ds2-automap-magenta-slots.md).

`rgn2area.py:426` sets `a.cycles` only for DS1 (`tag == 'D1'`), so DS2 areas get no cycling. DS2's DSUN.EXE (the same `vga_start_cycle` at file 0x2cee7, args slot, first, count, delay):
- Boot (file 0x69cf5, all with delay 1): slot 0 1..5, slot 1 6..10, slot 2 11..15, slot 3 16..23 and slot 4 24..31. These are not DS1's `BOOT_CYCLES`: DS2 has no 240..248 fire cycle.
- Per region (switch at file 0x68bee, region table at cs:0x553 with segment base 0x68850): slot 5 is 48..52 (5, delay 2) for region 55, 56..63 (8, delay 2) for 58, 32..36 (5, delay 2) for 60, and 40..47 (8, delay 2) for 61, 62 and 63. Every other region gets StopCycle(5).

## Do
- Add DS2 boot and region cycle tables, and use them in `rgn2area` for `D2` areas.
- Check which DS2 tiles and sprites use those slots. Add a DS2 scenario like `region_palette_cycle`.

## Justification
Lava, water and fire ramps in DS2 regions 55..63 and the UI's 1..31 ramps stay still in the port, while the original animates them.

## Result
**Done (agent, 2026-12-17).** Checked the task's DSUN.EXE claims at the bytes: boot at file 0x69cf5 pushes (count, delay=1) and (slot, first) for 0:1-5, 1:6-10, 2:11-15, 3:16-23, 4:24-31; the region switch at 0x68bee (cx=7, keys at cs:0x553 = 1, 0x37, 0x3a, 0x3c, 0x3d, 0x3e, 0x3f) gives slot 5 48-52 (55), 56-63 (58), 32-36 (60), 40-47 (61-63); no match calls StopCycle(5), region 1 leaves slot 5 alone. `sprites.DS2_BOOT_CYCLES`, `DS2_REGION_CYCLES` and `ds2_cycles(rid)` hold them; `rgn2area` uses them for `D2` areas and `actors.build` defaults DS2 static sprites to the DS2 boot ranges.
- Which tiles use them (area PNG pixels, 3x scale): region 63 (D2RG3F) has an orange lava pulse ramp in 40-47 over most of the map (3814 cycle animations); 60 (D2RG3C) a blue ramp in 32-36 (2400); 58, 61, 62 smaller; region 55 (D2RG37) has no 48-52 pixel in its background. Boot ranges are rare (D2RG3A 16-23: 121 tiles). Largest DS2 animation count 3815 (DS1 already has 9080 in D1RG1B).
- Player-visible: the lava of D2RG3F (the volcano core, "lava bubbles and churns") now turns; scenario `ds2_region_palette_cycle` checks its tile BAM D96989SN (13-entry cycle) and D2RG3A's 16-23 BAM, proven failing on main (BAM missing).
