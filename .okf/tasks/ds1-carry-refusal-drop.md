---
type: task
title: 'Remove the DS1 weight refusal to match the shipped DSUN.EXE (if the user chooses)'
description: 'DS1 computes its "Too heavy a load to carry" load as min(weights) - body weight, which is never positive, so it never refuses an item; drop DSCarry.py''s refusal if the user wants the port to match.'
status: draft
task_state: rejected
parent: ds1-carry-sum-decode
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSCarry.py, tools/items.py]
tags: [rules, inventory]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Remove the DS1 weight refusal

## Goal
Only if the user answers the open question in [ds1-carry-sum-decode](/tasks/ds1-carry-sum-decode.md) with "match DS1": a PC accepts any item move whatever its load, as in the shipped DS1.

## Context
- [Character rules](/gameplay/character-rules.md), Encumbrance, "What the refusal compares": the DS1 check asks its stat walker for the **min** (index 0) of field 6 (weight) over the PC and its links, and items never link their IT1R weight, so the load (min - body weight at char +0x0e) is never above 0 and the refusal never fires.
- [ds-carry-refusal](/tasks/ds-carry-refusal.md) added `DSCarry.py` (installed from `Game.EnterGame`), `dscarry.2da` (written by `tools/items.py`) and the scenario `carry_refusal`.

## Justification
The port's rule is DS1's evident intent but not its shipped behaviour; a player who knows DS1 can carry any load there.

## Done when
DSCarry is no longer installed (or no longer refuses), `carry_refusal` is replaced by a scenario that shows a PC above its max press accepting an item (inventory count goes up, no "Too heavy" message), and Character rules plus the [ds-vs-gemrb](/decisions/ds-vs-gemrb.md) encumbrance row say so.
