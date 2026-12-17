---
type: task
title: 'Psionics: Animal Affinity / Body Weaponry dice through FistStat and fistweap.2da'
description: 'The opcode 143 fist item is undone by every SetPlayerStat (SetupFist); try making SetupFist itself pick the power''s 1d10 / 2d4 fist: gemrb.ini FistStat names a stat DSPsionics.py sets while the power is up, and a darksun fistweap.2da row per power.'
status: draft
task_state: in-progress
parent: psionics-pm-exact-amounts
priority: 6
size: M
depends_on: [/tasks/psionics-pm-exact-amounts.md]
touches: [tools/pregens.py, gemrb/GUIScripts/darksun/DSPsionics.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Psionics: Animal Affinity / Body Weaponry dice through FistStat and fistweap.2da

**Opened (agent, 2026-12-12):** found by [psionics-pm-exact-amounts](/tasks/psionics-pm-exact-amounts.md).

## Finding
- DS sets the natural attack to at least 1d10 / 2d4 for 145 Animal Affinity / 151 Body Weaponry; the port gives +4 / +3 damage on every attack ([Psionics](/gameplay/psionics.md), "Port effects").
- The opcode 143 fist item was tried and does not hold: `GemRB.SetPlayerStat` → `CreateDerivedStats` → `pcf_level` → `Actor::SetupFist` puts `fistweap.2da`'s item (`FIST`) back, and DSPsionics.py writes the pool that way each round (scenario `psionics_fist_slot_reset`).
- `SetupFist` picks `gamedata->GetFist(GetBase(fiststat), level)`: row by the base value of the gemrb.ini `FistStat` stat (default IE_CLASS), from `fistweap.2da` (darksun has none: `FIST`).

## Do
- Check whether the port can set `FistStat` for darksun with a released GemRB (gemrb.ini is the GemRB game type's file; no own GemRB ships) and which unused stat could carry it; if not, record that and close.
- If it can: a darksun `fistweap.2da` (row 0 `FIST`, rows for the two powers' 1d10 / 2d4 items); DSPsionics.py sets the stat's base on the cast and back to 0 when the power ends or is dropped; check the weapon cache (`Inventory::CacheAllWeaponInfo`) refreshes so attacks use the new dice.

## Done when
A scenario shows the unarmed attack's dice 1d10 / 2d4 during the power and FIST after it ends, surviving a pool write; or the concept says why this route fails too.

## Why
DS's rule makes these powers an unarmed-only boost; the port's flat bonus also boosts weapon attacks.
