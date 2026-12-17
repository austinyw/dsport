---
type: task
title: 'Psionics: Animal Affinity / Body Weaponry dice through FistStat and fistweap.2da'
description: 'The opcode 143 fist item is undone by every SetPlayerStat (SetupFist); try making SetupFist itself pick the power''s 1d10 / 2d4 fist: gemrb.ini FistStat names a stat DSPsionics.py sets while the power is up, and a darksun fistweap.2da row per power.'
status: draft
task_state: done
verify: [psionics_natural_attack_dice, psionics_fist_slot_reset, psionics_psp_pool]
parent: psionics-pm-exact-amounts
priority: 6
size: M
depends_on: [/tasks/psionics-pm-exact-amounts.md]
touches: [tools/pregens.py, tools/spells.py, gemrb/override/gemrb.ini, gemrb/override/fistweap.2da, gemrb/GUIScripts/darksun/DSPsionics.py, tests/scenarios]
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

## Result
**Result (2026-12-17):** done. The route holds on the released GemRB: the port already ships its own `gemrb.ini`, so `FistStat` is now 164 (SCRIPTINGSTATE9, unused by the port and by GemRB but for opcode 282), and `gemrb/override/fistweap.2da` maps its base value to `FIST` (0), `DSFIST1` 1d10 (1, Animal Affinity) and `DSFIST2` 2d4 (2, Body Weaponry, which wins when both are up, as `80F5:2ACC`). `DSPsionics._fist` writes the row each pass and equips the fist again when it is in hand, which refreshes the cached dice. The SPLs only mark their user; the flat +4 / +3 is gone.
- `psionics_natural_attack_dice` (party 6's Gerakis, club 1d6 +2): unarmed FIST 1d4 → 1d10, still 1d10 after a PSP pool write, 2d4 with both up, 1d10 after Body Weaponry ends, FIST 1d4 after both; under Animal Affinity the club's dice and damage bonus stay 1d6 +2, and putting it away gives 1d10.
- Found: the port's plain FIST is the demo's 1d4, DS's is 1d2: [pc-fist-1d2](/tasks/pc-fist-1d2.md) (proposed).
