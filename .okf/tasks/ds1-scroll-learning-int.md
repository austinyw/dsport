---
type: task
title: 'DS1: do wizards copy scrolls, and does INT cap the spell level?'
description: 'No converted DS1 scroll carries opcode 147 and intmod.2da is the GemRB demo stub, so scroll learning and the INT spell-level check never run. Find the DS1 rule; if DS1 has scroll copying, convert it and give intmod.2da real values.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/difficulty-spell-learn-int.md]
touches: [tools/items.py, gemrb/GUIScripts/darksun/DSCharGenRules.py]
tags: [rules, spells, items]
verify: [scroll_learning, difficulty_monster_tohit]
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

## Result (2026-12-04)
DS1 has scroll copying with no INT limits: manual p14 and cluebook p124, quoted in [Character rules](/gameplay/character-rules.md) ("Scroll learning"). The 19 wizard scrolls are IT1R row 96, and the record `quantity` is the DS1 spell id. `tools/items.py` gives a scroll a cast header and an opcode-147 learn header when its spell has an SPL. Only DI01416 (Turn Pebble to Boulder) has one so far; the other 18 spells are [ds1-scroll-spells-spl](/tasks/ds1-scroll-spells-spl.md). `tools/rules.py` writes `INTMOD.2DA` (learn 100 %, level 9, 99 per level at every INT). With those values `CannotLearnSlotSpell`'s slider-gated INT check refuses nothing, so the slider makes no difference and no `Spellbook.py` patch is needed. New scenario `scroll_learning`; the `difficulty_monster_tohit` step now expects DI01416 to be the only copyable scroll. Preserver-only use and scroll names: [ds1-scroll-preserver-only](/tasks/ds1-scroll-preserver-only.md).

DS1 suite 133/133. DS2 suite 10/17: ds2_allegiance, ds2_death_give, ds2_journal_end also fail in main's DS2 receipt; ds2_exit_d2rg01, ds2_intr_first_visit, ds2_west_gate (and flaky ds2_travel) fail with or without the new intmod.2da, so not from this change: [ds2-exit-clicks-offscreen](/tasks/ds2-exit-clicks-offscreen.md).

## Done when
The DS1 rule is recorded with its source, the port matches it, and all scenarios pass.