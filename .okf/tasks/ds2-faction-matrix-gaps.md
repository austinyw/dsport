---
type: task
title: 'DS2: check the faction matrix cases the port skips (8 vs 8, 2/3 vs the party side, neutral casters)'
description: 'ds2-faction-infighting left three DS2 hostility-matrix cases out: 8 attacking 8, 2/3 attacking the party side 4/5/6, and a NEUTRAL faction caster casting at its foes. Check them in DS2 and port the ones it really does.'
status: draft
task_state: proposed
parent: ds2-faction-infighting
priority: 8
size: S
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: faction matrix cases the port skips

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
