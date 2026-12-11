---
type: task
title: 'Psionics: Detonate breaks an item, Inertial Barrier stops missiles'
description: 'Two Psychokinesis effects the SPLs only approximate: Detonate also breaks the target''s most breakable item (80F5:1F4B), and Inertial Barrier (Prot Missile 28) stops every missile, where the port gives AC +10 against missiles.'
status: draft
task_state: in-progress
parent: psionics-effects-psychokinesis
priority: 5
size: S
depends_on: [/tasks/psionics-effects-psychokinesis.md]
touches: [tools/spells.py, tests/scenarios]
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
