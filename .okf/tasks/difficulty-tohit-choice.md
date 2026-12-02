---
type: task
title: 'Difficulty and monster to-hit: user choice'
description: 'Pick how harder difficulty makes monsters hit more often: recommended a difficulty-gated ToHitModifier spell from a shared monster script (+2 Hard, +4 Hideous), since no difflvls.2da row reaches enemy to-hit.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/difficulty-tohit-options.md]
touches: [.okf/ideas/difficulty-monster-tohit.md]
tags: [rules, combat, decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Difficulty and monster to-hit: user choice

## Goal
Get the user's choice for [Difficulty raises monster to-hit](/ideas/difficulty-monster-tohit.md). The options, with source evidence, are in that idea.

**Result (2026-12-02):** the user accepted the script-applied to-hit spell, with monster to-hit -1 / 0 / +1 / +3 and enemy damage -10 % / 0 % / +25 % / +50 % for Easy / Balanced / Hard / Hideous. Written into the idea (accepted) and the build task.

## Questions for the user
1. GemRB 0.9.5 has no native way to raise enemy to-hit by difficulty: `difflvls.2da` luck reaches only actors with a player class (our monsters have class 0) and the enemy attack roll ignores the target's luck. Accept the recommended route, a translator-written to-hit spell (opcode 54) that a shared monster script applies at Hard and Hideous and removes when the difficulty is lowered?
2. How much: +2 at Hard and +4 at Hideous (10 % / 20 % more hits), or other values? Anything at Easy (a to-hit malus for monsters, or leave Easy to party luck)?
3. Keep GemRB's native enemy damage row (Hard +50 %, Hideous +100 %; Easy -50 % / -25 %), or set it to 0 so difficulty changes only to-hit (and whatever [Support difficulty settings](/tasks/difficulty-settings.md) adds)?

## Done when
The answers are written into the idea and into [difficulty-monster-tohit-build](/tasks/difficulty-monster-tohit-build.md); this task is done and the idea is `accepted` (or `rejected` with the reason).

## Depends on
- [Difficulty and monster to-hit: options](/tasks/difficulty-tohit-options.md) (done)
