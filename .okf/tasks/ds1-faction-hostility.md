---
type: task
title: 'DS1: monster faction hostility, if DS1 has it (reuse the DS2 SPECIFIC mark)'
description: 'DS2 groups fight each other (ds2-faction-infighting: SPECIFIC mark + DSCOMBAT faction blocks). Check whether DS1 has the same: rival groups in its allegiance bits (field 74) or DSUN.EXE, and scripted monster-vs-monster fights. If so, carry the DS2 mechanism over.'
status: draft
task_state: done
verify_none: 'research only: DS1 has no factions (EXE rule, record and script census); no build input changes'
priority: 4
size: M
depends_on: [/tasks/ds2-faction-infighting.md]
touches: [.okf/gameplay/allegiance-hostility.md]
tags: [ds1, translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:30:00Z
---

# DS1: monster faction hostility

**Opened (user, 2026-12-05):** "in DS 2 there are multiple groups that don't like each other. it may not have been implemented in DS 1 but probably should be." Approach chosen: script-side factions (option 1), no engine change: the faction rides in the CRE SPECIFIC byte and DSCOMBAT attacks the factions the game's hostility rule names, as [ds2-faction-infighting](/tasks/ds2-faction-infighting.md) does for DS2. See [Allegiance and hostility](/gameplay/allegiance-hostility.md).

## Context
- GemRB has one ally/neutral/enemy axis (EA); its own targeting (`NearestEnemyOf`, party AI, area spells) sees only that. Factions live in scripts only: monsters fight each other, but the party's auto-targeting and EA-filtered spells do not see the feuds. Accepted by the user.
- DS1's allegiance is a bit field (GPL field 74, `core.ALLEGIANCE_EA`), not DS2's 12-value enum; DS1 also has the "mind" byte (+0x1E). Whether any bit or value means a rival group is not known yet.

## Do
1. Read DSUN.EXE's hostility test (yuan-ti `dsun-exe-reference.md`, "The AI"; compare DS2's matrix at DS2 EXE 0x237dd) and the DS1 GPL for allegiance writes that set non-party, non-hostile groups or pit monsters against each other.
2. If DS1 has rival groups: reuse `core.ds2_specific` / `dscombat.FACTION_FOES` (generalise them per game), set SPECIFIC from the records and on each allegiance write, and add a scenario where a staged DS1 infight plays out with game-set state as the evidence.
3. If it has none: record why (the EXE test and the scripts checked) in the concept and close.

## Done when
A staged DS1 infight plays out in a harness scenario, or the concept records with evidence that DS1 has no factions.

## Result (2026-12-08)
DS1 has no monster factions; closed per "Do" step 3. The evidence is in [Allegiance and hostility](/gameplay/allegiance-hostility.md), section "DS1: no monster factions":
- The AI's enemy test is `allegiance & (3 - own)`, which gives two sides only.
- Record allegiances are 4/2/1 only (193/62/14 of 269).
- Every SET_ALLEGIANCE write passes 1, 2 or 4: 74,181 writes at 441 sites (52/352/37), from a temporary log in `actions.py` during one Stage A run, reverted afterwards.
- Berserk and Confused re-roll to 1 or 2.

GemRB's ALLY/ENEMY axis already covers DS1's party-side allies against monsters, so nothing changes in the build.
