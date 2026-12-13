---
type: task
title: 'Decode the DS1 carry-check sum and the +0x0e word'
description: 'Decode DSUN.EXE module 24 segtab 0x18:0x344 and the char record word +0x0e used by the "Too heavy a load to carry" check, and confirm DSCarry.py compares the same weight.'
status: draft
task_state: proposed
parent: ds-carry-refusal
priority: 8
size: S
touches: [gemrb/GUIScripts/darksun/DSCarry.py]
tags: [rules, inventory, reverse-engineering]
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