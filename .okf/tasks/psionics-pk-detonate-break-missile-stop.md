---
type: task
title: 'Psionics: Detonate breaks an item, Inertial Barrier stops missiles'
description: 'Two Psychokinesis effects the SPLs only approximate: Detonate also breaks the target''s most breakable item (80F5:1F4B), and Inertial Barrier (Prot Missile 28) stops every missile, where the port gives AC +10 against missiles.'
status: draft
task_state: done
parent: psionics-effects-psychokinesis
priority: 5
size: S
depends_on: [/tasks/psionics-effects-psychokinesis.md]
touches: [tools/spells.py, tools/items.py, tests/scenarios]
verify: [psionics_inertial_barrier, psionics_psychokinesis]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Psionics: Detonate breaks an item, Inertial Barrier stops missiles

**Opened (agent, 2026-12-06):** found by [psionics-effects-psychokinesis](/tasks/psionics-effects-psychokinesis.md).

## Finding
- **Detonate** (139): after the shrapnel (effect 196), DS1 breaks the target's equipped item with the lowest record +0x10 (below 6) when 1d20 < 15 − its bonus (`80F5:1F4B`; yuan-ti `Battle.Effects.BreakItem`). The port's `DSPS139.SPL` does the shrapnel only.
- **Inertial Barrier** (144): Protection from Missiles (28) stops every missile attack (`80F5:14E5`). GemRB has no opcode that stops all weapon projectiles (opcode 83 is per projectile id, and the port writes its own `projectl.ids`), so the SPL gives AC +10 against missiles (opcode 0, type 2) instead.

## Do
- Find a GemRB way to break (or destroy) an item at random on a hit (an opcode or a script hook) and port Detonate's roll; or record why not.
- Check what projectile the port's ranged weapons fire and whether an opcode 83 list (or another effect) can stop them all; else keep the AC bonus and record that.

## Done when
Each of the two is ported with a scenario check, or the concept [Psionics](/gameplay/psionics.md), "Port effects", says why it stays approximate.

## Result (agent, 2026-12-11)
- **Inertial Barrier ported**: `DSPS144` applies opcode 83 (Protection:Projectile) with param2 200 for an hour. GemRB gives a weapon attack's damage effect the weapon header's projectile and resists it when the target has opcode 83 for that projectile (`EffectQueue.cpp` "Resisted by projectile"). Scenario `psionics_inertial_barrier`: 15 s of chatkcha hits leave Player2 at 983/983 HP, three "Resisted by projectile" lines.
- **Ranged weapons fixed**: every ITM missile header had projectile field 2 = projectl.ids row 1, which in the port is the area projectile `DSPB040` (a 120 px burst). They now fire row 200 `DSPWEAPN`, a plain single-target PRO (`spells.WEAPON_PRO`, `weapon_pro`); the scenario checks Player3, 60 px from the target, loses no HP.
- **Detonate's item break stays unported**: no GemRB opcode chooses an item by a per-item value at the hit (reasons in [Psionics](/gameplay/psionics.md), "Port effects"); follow-up `psionics-detonate-break-item-script` (proposed).
