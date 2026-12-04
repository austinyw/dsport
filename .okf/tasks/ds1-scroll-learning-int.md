---
type: task
title: 'DS1: do wizards copy scrolls, and does INT cap the spell level?'
description: 'No converted DS1 scroll carries opcode 147 and intmod.2da is the GemRB demo stub, so scroll learning and the INT spell-level check never run. Find the DS1 rule; if DS1 has scroll copying, convert it and give intmod.2da real values.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/difficulty-spell-learn-int.md]
touches: [tools/items.py, gemrb/GUIScripts/darksun/DSCharGenRules.py]
tags: [rules, spells, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1: do wizards copy scrolls, and does INT cap the spell level?

## Context
[difficulty-spell-learn-int](/tasks/difficulty-spell-learn-int.md) found that GemRB's scroll learning (`InventoryCommon.ReadItemWindow` -> `Spellbook.CannotLearnSlotSpell`) is unreachable in the port: GemRB marks an item readable only when its 2nd header's first effect is opcode 147 (Learn spell), and `tools/items.py` writes no opcode 147. The port's `intmod.2da` is GemRB's demo stub (one `RESREF` column, no rows), so every `GetAbilityBonus (IE_INT, n, x)` is 0: the max spell level (column 1), the max known spells per level (column 2) and the learn chance (column 0, `Actor.cpp` roll) would all refuse.

## Approach
1. Find whether DS1 lets a preserver copy a spell from a scroll, and whether INT limits the spell level or the spells per level (manual, opends notes, the exe rules block). Record it with the source in [Character rules](/gameplay/character-rules.md).
2. If DS1 copies scrolls: write opcode 147 on wizard scrolls in `tools/items.py`, write a real `intmod.2da` (DS1 values, else AD&D 2e), and patch `Spellbook.CannotLearnSlotSpell` to run its INT check at every slider (like `PatchSetupHP`). Change the `difficulty_monster_tohit` step "no DS item is a copyable wizard scroll" to check the new behaviour.
3. If DS1 has no scroll copying: record it, and check whether anything else reads the stub `intmod.2da` (opcode 147, chargen, level-up).

## Done when
The DS1 rule is recorded with its source, the port matches it, and all scenarios pass.