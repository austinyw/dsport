---
type: task
title: 'Creatures with a psionic set use their powers in combat'
description: 'DS1 monsters with a psionic set (+0x46: Psurlons, Screamer Beetle, Blind One, ...) get the sets powers and PSPs, and DSCOMBAT picks a power by the sets weighted list as DS does.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/psionics-psp-pool.md, /tasks/psionics-effects-psychokinesis.md, /tasks/psionics-effects-psychometabolism.md, /tasks/psionics-effects-telepathy.md]
touches: [tools/actors.py, tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios]
tags: [ds1, combat, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Creatures with a psionic set use their powers in combat

**Opened (user, 2026-12-05):** split from the epic [creature-psionic-sets](/tasks/creature-psionic-sets.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A creature with a psionic set uses its powers like DS: the set's 10 bytes are the AI's weighted pick list ([Creature spell and psionic sets](/gameplay/creature-spell-sets.md)).

## Do
- Give each such CRE its set's powers (innate) and its `monsters.json` PSPs.
- DSCOMBAT: a power branch alongside the spell branch, weighted by the set, paid from the PSP pool.
- Scenario: a Psurlon uses a power on the party; the expect reads a game-set result.

## Note from psionics-psp-pool (2026-12-07)
The PC pool (`DSPsionics.py`, [DS1 psionics](/gameplay/psionics.md) "Port pool") keeps the current points in base `IE_XPVALUE`, which works only for party members: a monster's `IE_XPVALUE` is the XP its death awards. A monster's pool needs other storage (an actor LOCALS variable its DSCOMBAT script reads and decrements fits, since only scripts spend it); `DSPsionics` walks the party only.

## Done when
The Psurlon scenario passes; all scenarios pass.
