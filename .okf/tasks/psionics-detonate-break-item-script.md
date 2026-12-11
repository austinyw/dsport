---
type: task
title: 'Psionics: Detonate breaks the target''s most breakable item (script hook)'
description: 'DS1''s Detonate breaks the target''s equipped item with the lowest record +0x10 (below 6) when 1d20 < 15 - its bonus (80F5:1F4B); no GemRB opcode picks an item by such a value, so the port needs a script or GUIScript hook to do it.'
status: draft
task_state: proposed
parent: psionics-pk-detonate-break-missile-stop
priority: 7
size: S
touches: [tools/spells.py, tools/items.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Psionics: Detonate breaks the target's most breakable item (script hook)

**Opened (agent, 2026-12-11):** found by [psionics-pk-detonate-break-missile-stop](/tasks/psionics-pk-detonate-break-missile-stop.md).

## Why
Detonate (139) is ported as its shrapnel only ([Psionics](/gameplay/psionics.md), "Port effects"). DS1 then breaks the target's equipped item with the lowest record +0x10 (below 6) when 1d20 < 15 − its bonus (`80F5:1F4B`; yuan-ti `Battle.Effects.BreakItem`). GemRB's item opcodes need a fixed resref (`Item:Remove` 112, `Item:RemoveInventory` 123) or do something else (`DrainItems`, `DropWeapon`), so an SPL alone cannot choose the item.

## Do
- Check what "break" does to the item in DS1 (destroyed, or replaced by a broken version) in yuan-ti `BreakItem` and the exe.
- Find a hook the SPL can reach: e.g. opcode 146/148 cast of a helper spell whose effect sets a variable that a party or area script (or a GUIScript timer) reads to pick and remove the item by the build's per-item breakage table; or record why none works.
- Scenario: Detonate at a target wearing a known breakable item with the roll forced.

## Justification
Detonate's item loss is a real DS1 cost of being hit by it (a psionicist foe can wreck a PC's weapon); low priority since the damage part works.
