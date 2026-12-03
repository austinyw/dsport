---
type: task
title: 'DS2 build: animate DS2 creatures from their BMP-numbered SCMD and CBMP'
description: 'DS2 OJFFs have SCMD 0 at +14, so sprites.is_creature_sprite (SCMD 2 only) never fires and every DS2 NPC is a static image. DS2 keys SCMD and CBMP by the BMP number; creature_bam already reads both (ds2-party-figures).'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ds2-party-figures.md]
touches: [tools/actors.py, tools/sprites.py]
tags: [ds2, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: animate DS2 creatures from their BMP-numbered SCMD and CBMP

**Opened (agent, 2026-12-03):** found in [ds2-party-figures](/tasks/ds2-party-figures.md).

All 4479 DS2 OJFF records have 0 at +14 (DS1's SCMD id). DS2's 538 SCMD chunks and 130 CBMP chunks are numbered like the BMP they animate (SCMD 25 / CBMP 25 for BMP 25, the human male figure). `actors.ActorBuilder.build` calls `sprites.is_creature_sprite(chunk, scmd)`, which wants SCMD 2 and 15+ frames, so no DS2 creature gets a TYPE 21 animation: they all stand still as static BAMs.

## Do
- In `build`, take DS2's SCMD as the BMP's number when OJFF +14 is 0 (as `pc_figures` does), and treat a sprite as a creature when that SCMD has walk slots (action 1), not only SCMD 2.
- `sprites.creature_bam` already takes stand/walk from the SCMD's action 0/1 slots and the combat frames from CBMP (`combat_chunk`).
- Check that DS1's output stays byte-identical (ds2-party-figures compared all 237 DS1 creature BAMs old vs new code).
- Check the DS2 records' hot-spot flag (0x40, hx/hy) for jittering frames.

## Done when
A DS2 scenario shows an NPC creature walking with its own frames (screenshot), and DS1's creature BAMs are unchanged.
