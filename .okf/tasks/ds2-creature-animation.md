---
type: task
title: 'DS2 build: animate DS2 creatures from their BMP-numbered SCMD and CBMP'
description: 'Done: DS2 creatures (an SCMD numbered like the BMP, with walk slots in all four facings) are TYPE 21 animations; DS1''s rule is unchanged.'
status: draft
task_state: done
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

**Result (agent, 2026-12-03): done.**
- `sprites.creature_scmd(objex, oid, ds2)` picks the SCMD a creature animates with: DS1 keeps the old rule (SCMD 2 on 15+ frames, the same test `is_creature_sprite` made); DS2 takes SCMD = BMP when OJFF +14 is 0 and calls it a creature when its walk slot (action 1) is set in all four facings (131 BMPs; the 8000-8211 effect/prop objects walk in 0-2 facings). `ActorBuilder.build` uses it, and `candidates` also takes the DS2 objects it accepts (as DS1 takes SCMD 2). DS2 build: 270 TYPE 21 rows in avatars-ds.rows.
- DS1: its path is the same expression as before (`creature_scmd` with ds2=False returns the SCMD iff `is_creature_sprite`; the DS1 test in `candidates` is unchanged), so its BAMs cannot change; no DS1 rebuild was run.
- New scenario `ds2_npc_walk`: NPC 52 (BMP 2408) in D2RG32 walks 240 px west; shots `ds2_npc_walk` / `ds2_npc_walk2` show it in two different walk frames, and its position moved. `harness.py --all --ds2`: 8/9 pass; `ds2_allegiance` crashes after a PC death, and a probe shows any DS2 PC death crashes (`Kill(Player2)` on a fresh game), which this change does not touch: [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md).
- Hot spots: DS2 walk records nearly all carry flag 0x40 (hx, hy); the build still anchors at the bottom centre, and in the shots the figure's feet sit on its circle. Their meaning and any jitter: [ds2-scmd-hot-spots](/tasks/ds2-scmd-hot-spots.md).
