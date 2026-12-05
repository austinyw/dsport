---
type: task
title: 'DS2 build: place creature frames by their SCMD hot spots'
description: 'DS2 SCMD walk records carry flag 0x40 hot spots (hx, hy); creature_bam anchors every frame at its bottom centre instead. Work out what hx/hy mean and whether walking figures jitter.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/ds2-creature-animation.md]
touches: [tools/sprites.py]
tags: [ds2, sprites]
verify: [ds2_npc_walk]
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

## Outcome (agent, 2026-12-04)
- **hx/hy**: DS2 DSUN.EXE file 0x28D4E is the same test as DS1's `1DF3:1D8A`: a creature's hot spot is (width / 2, height) unless the record has flag 0x40, then (hx, hy); the frame is drawn at world position minus the hot spot, with no mirror term (DS1 `217D:0070`), so hx counts on the frame as drawn. Recorded in [Dark Sun data formats](/reference/dark-sun-data-formats.md) ("DS2 creatures", "Sprites / SCMD").
- **Jitter**: measured over all 524 walk cycles of the 131 DS2 creature SCMDs (head position against the anchor; GemRB moves actors smoothly, DS2 by the records' dx/dy). hy halves the vertical bob (spread 1.5 px against 3.0 px at the bottom row; SCMD 25 N walk: head -28/-30 with hy, -36/-32 at the bottom, a 4 px = 12 screen px jump per step). hx makes it worse (4.2 px against 3.4 px at the centre) and puts the E/W stand frame (hx 0) 6 px beside its position.
- **Change**: `sprites.creature_bam(..., hot_y=True)`, passed by `actors.py` for DS2 only, anchors flag-0x40 frames (stand, walk, attack) at (width / 2, hy); frames are keyed by hy too. DS1 passes `hot_y=False` (default), so its BAMs are unchanged by construction (and DS1's only flag-0x40 SCMDs, 3-6 and 28, are not creature SCMDs). Checked on the built BAMs of SCMD 25 and 2408: N walk top -28/-30 (was -36/-32), W walk -30 throughout (was -31/-30).
