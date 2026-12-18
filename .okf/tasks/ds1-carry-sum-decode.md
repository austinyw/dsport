---
type: task
title: 'Decode the DS1 carry-check sum and the +0x0e word'
description: 'Decode DSUN.EXE module 24 segtab 0x18:0x344 and the char record word +0x0e used by the "Too heavy a load to carry" check, and confirm DSCarry.py compares the same weight.'
status: draft
task_state: done
parent: ds-carry-refusal
priority: 8
size: S
touches: [gemrb/GUIScripts/darksun/DSCarry.py]
tags: [rules, inventory, reverse-engineering]
verify_none: 'decode and docs only (character-rules, task notes); no code, data or scenario changed'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-13T04:00:00Z
---

# Decode the DS1 carry-check sum

## Goal
Know exactly which weight DS1 compares with the max press when it refuses an item move, so DSCarry.py matches it.

## Context
- [ds-carry-refusal](/tasks/ds-carry-refusal.md) ported the refusal as target load + item weight > `GetMaxEncumbrance(pc)`. DSUN.EXE (module 24, file 0x6f248..0x6f2ac) calls a sum at far segtab 0x18:0x344 (resident file 0xd9a4, args char, &local, 0x10000, 0, 0), subtracts the char record's word +0x0e (0x47-byte records at [0x1661]) and compares with `cap(char, 1)`. If the subtracted word is something not counted (equipped armour, a racial allowance), the port refuses slightly too early.

## Justification
The port's check may differ from DS1 by the +0x0e term; decoding it is cheap and settles it.

## Done when
The sum and the +0x0e word are named in [Character rules](/gameplay/character-rules.md), and DSCarry.py (plus `carry_refusal`) matches them, or the task notes they already match.

## Findings (2026-12-17, static read of DSUN.EXE + GPLDATA `GPLX 1`)
- The +0x0e word is field 6 ("weight") of the character record: the PC's **body weight** in tenths of a pound (SEGOBJEX RDFF 32000-32003: half-giant 8000, others 2000). Field 6 is also IT1R +4 (item weight); the item, combat and name records have no field 6.
- The sum function (file 0xd9a4) walks the PC and its link fields (GPLX 1 +0x44B: item -> name, next item, contents; combat -> char record, carried item ids) and returns one dword of {min, max, sum, count, 3 flags} picked by its 4th argument. The caller passes 0 = **min**.
- So DS1's load = min(defined field-6 values) - body weight. Items never contribute (an item does not link its IT1R pointer, field 4), and min <= body weight anyway: the load is always <= 0 and **the "Too heavy a load to carry" refusal never fires in DS1** (a walk that missed the body would refuse every pickup instead, which DS1 does not do). Written into [Character rules](/gameplay/character-rules.md), Encumbrance.
- DSCarry.py therefore does **not** match DS1: it refuses moves DS1 allows. It matches the designers' evident intent (body + carried - body = carried load vs max press). Not checked at run time (DOSBox would open a visible window).

## Open question (user)
Keep the port's refusal (DS1's intended rule, as `ds-carry-refusal` shipped it) or remove it to match the shipped DS1, which never refuses an item for weight (the max-press speed halving in `strmod.2da` would then be the only weight effect)? Optional check before deciding: in DS1 under DOSBox, load one PC past its max press (STR 10: 115 lb) by picking up heavy items; if the pickup is never refused, the decode holds. Follow-up for the removal: [ds1-carry-refusal-drop](/tasks/ds1-carry-refusal-drop.md) (proposed). No code changed here.

## Answer (user, 2026-12-17)
- Keep the refusal: the party should have a weight limit. [ds1-carry-refusal-drop](/tasks/ds1-carry-refusal-drop.md) rejected; `DSCarry.py` and `carry_refusal` stay as they are.
