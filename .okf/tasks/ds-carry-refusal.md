---
type: task
title: 'Refuse an item move above the DS1 max press ("Too heavy a load to carry")'
description: 'DS1 refuses to put an item on a PC whose load would pass the STR max press; GemRB only halves the speed there. Port the refusal if GemRB has a native hook for it.'
status: draft
task_state: in-progress
priority: 7
size: M
depends_on: [/tasks/ds-encumbrance-rule.md]
touches: [gemrb/GUIScripts/darksun/GUIINV.py]
tags: [rules, inventory]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T20:00:00Z
---

# Refuse an item move above the DS1 max press

## Goal
Giving, picking up or dragging an item onto a PC whose load would go above their STR max press fails with DS1's "Too heavy a load to carry" message, as in DSUN.EXE.

## Context
- [Character rules](/gameplay/character-rules.md), Encumbrance: the DS1 check is in module 24 (file 0x6f248..0x6f2ac): a sum from far call segtab 0x18:0x344 (resident file 0xd9a4, args char, &local, 0x10000, 0, 0), minus the char record's word +0x0e (0x47-byte records at [0x1661]), compared with the max press `cap(char, 1)`; failure shows DGROUP 0x19b0 "Too heavy a load to carry". What the sum and the +0x0e word are is not yet decoded (likely the load with the new item, and something not counted).
- `strmod.2da` WEIGHT_ALLOWANCE is already the max press ([task](/tasks/ds-encumbrance-rule.md)), so `GemRB.GetMaxEncumbrance(pc)` gives the limit in lb.
- Native first ([Working rules](/project/working-rules.md)): check whether GemRB's inventory GUI (GUIINV drag/drop, `GemRB.DropDraggedItem`) or pickup already refuses overweight moves somewhere before adding a check in our GUIScripts.

## Approach
Decode the sum function enough to know which weight DS1 compares. Then add the check where our GUIScripts move items (inventory drop, give to another PC, ground pickup), with the DS1 string in the TLK.

## Done when
A scenario loads a STR 10 PC to near 115 lb and checks that a further heavy item is refused with the message while a light one is accepted.
