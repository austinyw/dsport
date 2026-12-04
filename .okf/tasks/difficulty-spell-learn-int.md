---
type: task
title: 'Difficulty: spell learning skips the INT check at the default slider 2'
description: 'GemRB''s shared Spellbook.CannotLearnSlotSpell checks a spell''s level against INT only at slider >= 3; the port now starts at slider 2 (DS Balanced). Find what DS1 does and make the check independent of the slider if DS has it.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/difficulty-default-level.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py]
tags: [rules, spells, difficulty]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Difficulty: spell learning skips the INT check at the default slider 2

## Context
[difficulty-default-level](/tasks/difficulty-default-level.md) made a new game start at `Difficulty Level = 2` (CORE = DS Balanced). GemRB's shared `GUIScripts/Spellbook.py` `CannotLearnSlotSpell` has `hard = GemRB.GetVar ("Difficulty Level") >= 3` and only then refuses a spell whose level is above `GetAbilityBonus (IE_INT, 1, int)` (`LSR_LEVEL`). At slider 2 a low-INT wizard can now learn (from a scroll) a spell above its INT's maximum spell level; at slider 3 (the old default) it could not. The HP rolls had the same slider gate and got `DSCharGenRules.PatchSetupHP`.

## Approach
1. Find whether DS1 limits learnable spell level by INT (opends notes, the exe rules block, walkthroughs). Note the source in [Character rules](/gameplay/character-rules.md).
2. If DS has the limit at every level: patch `Spellbook.CannotLearnSlotSpell` the same way as `PatchSetupHP` (run it as if at slider 3), with a scenario step. If DS has no such limit: also drop it at slider 3 and above, or leave GemRB's gate, and record which.

## Result
No patch needed (2026-12-04): `CannotLearnSlotSpell` is unreachable in the port. No converted DS1 item carries opcode 147, so GemRB never offers to copy a scroll, and the slider gate changes nothing. `intmod.2da` is GemRB's demo stub (all 0), which would refuse every spell if it were reached. Recorded in [Character rules](/gameplay/character-rules.md); scenario `difficulty_monster_tohit` checks no built ITM is a copyable scroll. The DS1 rule itself (scroll copying, INT cap) is [ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md).

## Done when
The INT check matches DS1 at every slider, a scenario checks it, and all scenarios pass.
