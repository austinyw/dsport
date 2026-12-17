---
type: task
title: 'Thri-kreen PCs fight with their natural attacks (K''Ratchek 4x1D4+7, bite 1D4+8)'
description: 'DS1 shows K''Ratchek''s claws as <4x1D4+7> and a bite <1D4+8>; monsters get DN* natural-attack ITMs but a thri-kreen PC fights with the generic fist.'
status: draft
task_state: open
parent: ds1-starting-party-vs-captures
priority: 6
size: M
depends_on: []
touches: [tools/pregens.py, tools/actors.py, tools/items.py, gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Thri-kreen PC natural attacks

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Captures 010 and 014: K'Ratchek's damage lines are the chatkcha 1D6+2 and, in angle brackets, `<4x1D4+7>` (claws) and `<1D4+8>` (bite); her SEGOBJEX record 32001 has natural_attacks [{halves 8, 1d4}, {halves 2, 1d4+1}]. Monsters already get a natural-attack ITM ([monsters-full-cre](/tasks/monsters-full-cre.md), `DN*`); party 6 and custom thri-kreen PCs get the template's fist. Decide how a PC uses them (a fist replacement per race, as the DS2 thri-kreen too) and check K'Ratchek's attacks in `ds1_default_party`.

## Answer (user, 2026-12-06)
Agreed: an unarmed thri-kreen PC uses a per-race fist replacement carrying the claws and the bite (DS1 and DS2 thri-kreen alike), not the generic fist.

## Done when
A thri-kreen PC unarmed fights with 4 claw attacks of 1D4 (+STR) and the bite, as DS1 shows.

## Note (agent, 2026-12-17)
The fist item is now chosen by `fistweap.2da` (row = base value of stat 164, gemrb.ini `FistStat`; task [psionics-fist-stat-route](/tasks/psionics-fist-stat-route.md)). `DSPsionics._fist` writes that stat for every party member each pass (0 = `FIST`, 1 and 2 the psionic fists), so a per-race fist needs its own rows there and `_fist` has to pick them; a fist item put in the slot any other way is replaced by GemRB's `SetupFist`.
