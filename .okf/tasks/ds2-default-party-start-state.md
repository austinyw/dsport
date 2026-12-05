---
type: task
title: 'DS2 default party: PSI, AC, starting HP, weapons and gold as the captures show'
description: 'Compare the port''s DS2 default party at game start with the captures'' PSI, AC, current HP (Thy''rokh 47/72), weapons and 5,000 gold, and fix or file each difference.'
status: draft
task_state: proposed
parent: ds2-roster-party-portraits
priority: 6
size: S
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/pregens.py, tests/scenarios/ds2_new_game.json]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 default party: PSI, AC, starting HP, weapons and gold as the captures show

**Opened (agent, 2026-12-05):** follow-up of [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md), which matched names, order, race, sex, alignment, classes, levels, abilities, EXP and max HP of the four to [DS2 screen captures](/reference/ds2-captures.md) "Default party" (all equal after the alignment fix).

## Not compared yet
| | Ar'Anda | Terrannus | Thy'rokh | Gerakis |
|---|---|---|---|---|
| PSI (record +12 = combat +2) | 96 | 31 | 33 | 27 |
| AC | 4 | 2 | 0 | 5 |
| HP at start | 48/48 | 64/64 | **47**/72 | 165/165 |
| Weapons | Sling, Dagger, +1 Longsword | +1 Longsword | +1 Chatchka, +1 Gythka | +4 Dragonsbane, +1 Longsword |

Party gold 5,000. Where the 47 HP and the equipment come from (CHARSAVE.GFF item chunks per CHAR id, or a start script) is not known.

## Do
- Check each row against the port's game start (`ds2_new_game`), find the source of each value in CHARSAVE.GFF / the start script, and fix or file each difference; add the checks to `ds2_new_game`.

## Done when
`ds2_new_game` checks PSI, AC, current HP, the weapons and the gold of the default party against the captures, and passes.
