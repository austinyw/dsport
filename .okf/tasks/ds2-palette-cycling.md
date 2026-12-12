---
type: task
title: 'DS2 background palette cycling (boot 1..31 and the per-region slot 5)'
description: 'rgn2area gives DS2 areas no palette cycles (DS1 only); DSUN.EXE arms five boot cycles in 1..31 and a per-region cycle for regions 55, 58, 60, 61, 62, 63.'
status: draft
task_state: proposed
parent: ds2-automap-magenta-slots
priority: 8
size: S
touches: [tools/sprites.py, tools/rgn2area.py]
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
