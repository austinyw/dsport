---
type: task
title: 'DS2 build: place creature frames by their SCMD hot spots'
description: 'DS2 SCMD walk records carry flag 0x40 hot spots (hx, hy); creature_bam anchors every frame at its bottom centre instead. Work out what hx/hy mean and whether walking figures jitter.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/ds2-creature-animation.md]
touches: [tools/sprites.py]
tags: [ds2, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: place creature frames by their SCMD hot spots

**Opened (agent, 2026-12-03):** found in [ds2-creature-animation](/tasks/ds2-creature-animation.md).

Nearly all DS2 creature walk records have flag 0x40 and a hot spot ([Dark Sun data formats](/reference/dark-sun-data-formats.md), "DS2 creatures"). SCMD 25 (human male) E walk: frames 8 9 2 10 11 (15, 21, 12, 15, 23 px wide), hx 6 9 0 0 6, hy 30; its W walk (mirrored) uses hx 0 3 0 0 2 on the same frames, so hx is neither the frame's centre nor a mirrored anchor. `sprites.creature_bam` keys frames by (sheet, frame, mirror) and anchors at the bottom centre (`_frame`), so the hot spots are ignored; `effect_bam` uses (hx, hy) directly as the anchor.

## Do
- Read DS2 DSUN.EXE's SCMD draw code for flag 0x40 (DS1's is in dsun-exe-reference) to learn what hx/hy offset.
- Record a DS2 NPC walking (`ds2_npc_walk` with `--record`) and compare with the bottom-centre placement; if the figure jitters, key frames by hot spot too and anchor them by it (DS2 only: DS1's creature BAMs must stay byte-identical).

## Done when
The meaning of hx/hy is recorded in the data-formats reference, and DS2 walking figures keep their feet still in a recording (or the task records that bottom-centre already does).
