---
type: task
title: 'DS1 PC attacks per round: Gerakis''s 1.5x (gladiator 3/2)'
description: 'DS1 shows Gerakis (gladiator 3) at 1.5 attacks; his record stores attack halves 3 (K''Ratchek 3, Cermak 2, Cilla 2). GemRB gives every PC 1 attack from its weapon-style table, overriding the CRE byte.'
status: draft
task_state: proposed
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: []
touches: [tools/rules.py, tools/pregens.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 PC attacks per round

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Captures 009/013: Gerakis "DAM: 1.5x1D6+12"; Cermak and Cilla 1x. SEGOBJEX records 32000-32003 store attacks_halves 3 3 2 2. Tried (2026-12-06): writing the CRE attacks byte 0x53 (7 = 3/2) for party 6. It was in the CRE, but GemRB read IE_NUMBEROFATTACKS 2 for all four: `Actor.cpp` (around line 3080) resets a PC's base APR to 2 + the weapon-style bonus (`GetStyleExtraAPR`, wspatck.2da by proficiency) once a weapon is equipped.

## Do
- Find DSUN.EXE's PC attack rule (gladiator 3/2 from level 1? fighters by level?) and express it the GemRB way: wspatck.2da rows, or a permanent APR effect in CLABGLAD (`rules.GLAD_ABILITIES`) like DSGLADAC.
- Assert IE_NUMBEROFATTACKS 3 for Gerakis in `ds1_default_party`.

## Done when
Gerakis fights with 3 attacks per 2 rounds, as DS1 shows.
