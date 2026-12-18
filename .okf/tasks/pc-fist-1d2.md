---
type: task
title: 'A PC''s plain fist does 1d2, as in DS, not the demo''s 1d4'
description: 'The port''s FIST.ITM is the GemRB demo''s (1d4 crushing); DS''s natural attack of an ordinary character is 1d2. Write FIST.ITM with DS''s dice in both builds.'
status: draft
task_state: in-progress
parent: psionics-fist-stat-route
priority: 6
size: S
depends_on: []
touches: [tools/pregens.py, tests/scenarios]
verify: [pc_fist_dice, psionics_natural_attack_dice]
tags: [ds1, ds2, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# A PC's plain fist does 1d2

**Opened (agent, 2026-12-17):** found by [psionics-fist-stat-route](/tasks/psionics-fist-stat-route.md).

## Finding
- `build/<game>/override/fist.itm` is the demo's: one melee ability, 1d4 crushing.
- DS's default natural attack is 1d2: it is the most common one in `extract/ds1/records/monsters.json` (111 records) and `extract/ds2/records/monsters.json` (194), and yuan-ti's `Combatant.NaturalAttacks` default.

## Do
- `pregens.write_fists` already copies FIST.ITM with other dice for the psionic fists: give FIST itself 1d2 there (after the copies, or from the same template).
- Check that creatures without a natural-attack ITM, which also fight with FIST, are meant to have 1d2 too.
- Thri-kreen PCs have their own attacks: [ds1-thrikreen-pc-natural-attacks](/tasks/ds1-thrikreen-pc-natural-attacks.md).

## Done when
A scenario shows an unarmed human PC's dice as 1d2 (`GemRB.GetCombatDetails`), and `psionics_natural_attack_dice` still passes.

## Why
Unarmed PCs do about 1 point more damage per hit than in DS (average 2.5 instead of 1.5).
