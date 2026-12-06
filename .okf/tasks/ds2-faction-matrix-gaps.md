---
type: task
title: 'DS2: check the faction matrix cases the port skips (8 vs 8, 2/3 vs the party side, neutral casters)'
description: 'ds2-faction-infighting left three DS2 hostility-matrix cases out: 8 attacking 8, 2/3 attacking the party side 4/5/6, and a NEUTRAL faction caster casting at its foes. Check them in DS2 and port the ones it really does.'
status: draft
task_state: done
parent: ds2-faction-infighting
priority: 8
size: S
touches: [tools/dscombat.py, tools/translate/core.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/ds2_faction_matrix.json]
verify: [ds2_faction_matrix, ds2_faction_staged]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: faction matrix cases the port skips

**Result (2026-12-06):** Checked all three cases directly in DS2 `DSUN.EXE` (`0x23821-0x23992`) and DS2's full record/script census: (1) **8 vs 8**: NOT what DS2 does — `0x23821` explicitly skips `A.allegiance == B.allegiance`, and mask `0x0c58` (`0x2388c`) is `{3,4,6,10,11}` (no bit 8 or 9, correcting `opends object-formats.md`); (2) **2/3 vs 4/5/6 & exact matrix**: ported by marking all fighting DS2 allegiances `2..11` in `core.DS2_FACTIONS` (`SPECIFIC`) and updating `dscombat.FACTION_FOES` to the exact symmetric 12x12 EXE matrix (fixing 2/7/10/11 and adding 4/5/6 <-> 2/3, verified against `DSUN.EXE` in `dscombat.py --selftest`); (3) **NEUTRAL 2/3 casters**: not present in DS2 (0 allegiance-2 records/scripts; all three allegiance-3 creatures — Jestris 437, Magnolia 4, White Knight 223 — have `spell_set = 0`). Scenario `ds2_faction_matrix` proved (`--prove`) and passed; `todo_summary.py ds2` unchanged (4878 sites: 1202 conditions, 855 skipped bodies).

**Opened (agent, 2026-12-04):** follow-up of [ds2-faction-infighting](/tasks/ds2-faction-infighting.md); see
[Allegiance and hostility](/gameplay/allegiance-hostility.md), "Monster-faction infighting".

## Found
- The matrix as read (EXE 0x237dd) has {2,7,8} fight 8, so 8s would fight each other. GPL 66 sets three Draxans
  to 8 together, which makes that reading doubtful; `FACTION_FOES` leaves 8 off 8's list.
- 2 fights 4/6 and 3 fights 5/6 in the matrix, but 4/5/6 carry no faction mark (they are ALLY), so the
  NEUTRAL 2/3 never attack them.
- DSCOMBAT's spell blocks aim at `NearestEnemyOf(Myself)`, so a NEUTRAL faction caster (2/3) never casts at its
  faction foes, only melee.

## Do
- In DOSBox (DS2), stage GPL 66 (or any two allegiance-8 creatures in sight of each other) and see whether the 8s
  fight each other; check the matrix bytes at 0x237dd again for the 2/3 → 4/5/6 entries.
- Port what DS2 really does: add 8 to 8's foes (with a guard against one group), add ALLY targets for 2/3,
  and/or a faction-target variant of the cast blocks.

## Done when
Each case is either ported with a scenario or recorded here as not what DS2 does.
