---
type: task
title: 'DS1: region-entry random encounters (GPL 98) as a compact runtime state machine'
description: 'GPL 98 spawns a random monster group on region entry; forked statically it never reaches its CLONE, so the build walks only its tail. Generate a small per-region BAF state machine that rolls, picks the monster, count and cell at runtime and spawns hostile copies.'
status: draft
task_state: proposed
parent: ds1-region-random-encounters
priority: 3
size: L
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, gameplay]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T12:00:00Z
---

# DS1: GPL 98 encounters as a runtime state machine

**Opened (agent, 2026-12-18):** from [ds1-region-random-encounters](/tasks/ds1-region-random-encounters.md), which found the
static translation spawns nothing and made the build walk only GPL 98's tail (`core.CALL_ENTRY`).

## Context
- Callers: MAS 3, 4, 5, 7, 8, 9, 10, 15, 20, 27, 31, 33, 34, 35, GPL 78@0x00d6 and GPL 109@0x0ef8, each right after
  a constant `gnum[77] = p` (10 .. 100) and usually `gflag[394]`/`gflag[395]` (MAS 35's first call has no set: p is
  the 0 the last call left). So p is static at every call site.
- GPL 98 (`extract/ds1/gpl/gpl098.gpl`): `IF RAND(99) < gnum[77]`: CALL_GLOBAL 86 (party strength gnum 35/72),
  `COMPARE(gname[4])` picks a region case (2, 4-10, 15, 18, 20, 27, 31, 33-35) that loads a 9-monster table into
  gnum 62, 61, 60, 59, 58, 3, 13, 57, 27 (@0b13 .. @0cf3) and 4 + 4 spawn cells into lnum 13-28 (`lflag[4]` is
  always 0, so the fixed-cell branch is dead). `lnum[0] = RAND(999)` (`RAND(666)` with gflag[138]) picks the
  monster by thresholds 50/125/225/325/450/575/725/875 and its count (`RAND(k)+c`, +`RAND(1)+1` with gflag[138]).
  With 50 %: a second group (same roll, or a fresh `RAND(999)` when gflag[394]). Cells: one of 4 per group (RAND(3)).
  Each copy: REQUEST 18, mind 2 (`.75 = 2`, DSCOMBAT), `CREATE_INLOS_TRIGGER(22, 74, copy, 18)`; monsters 289,
  290, 293 also bring 2 of 296. Then gflag[189] = 1 (GPL 99 removes the monsters on leaving, GPL 38/62/80/82).
- DS quirk to keep or decide: with no second group and the "B cell first" half (25 % of encounters) the code CLONEs
  `NUMTONAME(lnum[3])` with lnum[3] unset, so nothing spawns but gflag[189] is set.
- Why the static walk failed: the CLONE object is `NUMTONAME(lnum[1])` with lnum[1] = lnum[11] = gnum[62..27]
  after a loop cut (runtime), counts are RANDs, and every RAND forks: 379 blocks in D1RG23, 12,102 GPL98 TODOs.

## Approach
1. At a GPL 98 call, emit `SetGlobal("DS_ENCP","GLOBAL",p)` (+ the gflag[394] value) and the tail resets.
2. Per calling region, generate blocks: roll (`Global(DS_ENCP,p) RandomNumLT(100,p+1)`, first-true-wins fallback
  clears it), `SetGlobalRandom` for the monster roll, one block per (monster bucket, cell) creating its count
  (count via a second SetGlobalRandom and a per-pass decrement), DSCOMBAT and the 296 escort; gflag[189] = 1.
3. Register the copies' sight handler (GPL 74@0x16, range 18) through the template-creature path.
4. Scenario: enter D1RG05 (MAS 5: p = 100) and expect one of its 9 monsters hostile near a table cell.

## Justification
Random encounters are original DS1 gameplay (the outdoor regions' fights and XP); the port has none of them.
