---
type: task
title: 'Trace the DS2 monster power details the port simplified: mode-0 use, DS:0x420E, Engulfed, Suffocating, Burning'
description: 'ds2-monster-attack-powers ported the special-attack powers with five untraced guesses; read DS2.EXE for when the AI uses a mode-0 power, what DS:0x420E holds, and what Engulfed (30), Suffocating (100) and Burning (19) do each round and what ends them.'
status: draft
task_state: proposed
parent: ds2-monster-attack-powers
priority: 6
size: M
depends_on: [ds2-monster-attack-powers.md]
touches: [tools/spells.py, tools/dscombat.py, .okf/reference/2e-dark-sun/monster-defenses.md]
tags: [ds2, creatures, combat, reverse-engineering]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Trace the DS2 monster power details

**Opened (agent, 2026-12-11):** follow-up of [ds2-monster-attack-powers](/tasks/ds2-monster-attack-powers.md).

## Why
The port's DS2 monster powers (`spells.MONS`, "Port of the attack byte" in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md)) rest on five guesses:
1. A mode-0 power (breath, mind blast, engulf) is used once a fight, first. DS2.EXE reads it at ovr4+0x15D6, ovr5+0x80E/0x83C and ovr28+0x1526. When and how often it is used is not traced.
2. Mode 2 picks 287 or 288 by the global `DS:0x420E` (≤ 0x13 for codes 1-4, ≥ 0x12 for the Tarrasque). The port assumes 287 and gives the Tarrasque nothing.
3. Engulfed (condition 30, "indefinite") is a hold for the fight.
4. Suffocating (condition 100, Earth Drake breath) is only its 1d2 damage.
5. Burning (condition 19, 2d4 rounds) deals its 1d10 once.

## Do
1. Trace each item in DS2.EXE with `tools/x86dis16.py`. Look at the condition timers for 19, 30 and 100, and for who writes `DS:0x420E`.
2. Fix `spells.MONS` / `MONS_ON_HIT` and `dscombat.mons_blocks` where DS2 differs. Update the doc section.

## Done when
Each guess is either replaced by DS2.EXE's rule or written up as kept with the reason, and `ds2_fire_drake_breath` still passes.
