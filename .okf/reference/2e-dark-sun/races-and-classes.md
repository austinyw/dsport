---
type: reference
title: "2e Dark Sun: races, abilities and level limits"
description: "Campaign Setting Tables III-V (racial ability ranges, ability adjustments, class availability and level limits) checked against DSUN.EXE and tools/rules.py."
status: draft
tags: [reference, rules, races, chargen, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T22:00:00Z
sources:
  - id: cs-p7
    resource: "Dark Sun Campaign Setting, Revised and Expanded, book page 7, Tables III-IV (pdf page 139)"
  - id: cs-p8
    resource: "Dark Sun Campaign Setting, Revised and Expanded, book page 8, Table V (pdf page 140)"
---

# 2e Dark Sun: races, abilities and level limits

DSUN.EXE stays authoritative for what DS1 does ([Character rules](/gameplay/character-rules.md)); this records the book and where DS1 differs.

## Table IV: racial ability adjustments (STR DEX CON INT WIS CHA)
Dwarf +1 -1 +2 0 0 -2 · Elf 0 +2 -2 +1 -1 0 · Half-elf 0 +1 -1 0 0 0 · Half-giant +4 0 +2 -2 -2 -2 · Halfling -2 +2 -1 0 +2 -1 · Mul +2 0 +1 -1 0 -2 · Thri-kreen 0 +2 0 -1 +1 -2 · Human none. No adjustment raises a score above 24 or below 3.
The exe's modifiers (`rules.RACES`) equal these for every race except the **half-giant**: the exe has +4 -5 +2 -5 -3 -3. The exe wins.

## Table III: racial ability ranges (min/max before adjustment)
| | STR | DEX | CON | INT | WIS | CHA |
|---|---|---|---|---|---|---|
| Dwarf | 10/20 | 5/20 | 14/20 | 5/20 | 5/20 | 5/20 |
| Elf | 5/20 | 12/20 | 8/20 | 8/20 | 5/20 | 5/20 |
| Half-elf | 5/20 | 8/20 | 5/20 | 5/20 | 5/20 | 5/20 |
| Half-giant | 17/20 | 5/15 | 15/20 | 5/15 | 5/17 | 5/17 |
| Halfling | 5/20 | 12/20 | 5/20 | 5/20 | 7/20 | 5/20 |
| Mul | 10/20 | 5/20 | 10/20 | 5/20 | 5/20 | 5/20 |
| Thri-kreen | 8/20 | 15/20 | 5/20 | 5/20 | 5/20 | 5/17 |

DS1 ignores these: it rolls best of 4 x (4d4+4) (8..20) for every race, so abracerq keeps 8..20.

## Table V: class availability and level limits
Level limits (* = unlimited, - = not available), DS1 classes only:

| Class | Dwarf | Elf | Half-elf | Half-giant | Halfling | Mul | Thri-kreen |
|---|---|---|---|---|---|---|---|
| Fighter | 16 | 14 | * | 16 | 12 | * | 16 |
| Gladiator | * | 10 | * | 14 | 12 | * | 15 |
| Ranger | - | 16 | 14 | 8 | 16 | - | 12 |
| Preserver | - | 15 | 12 | - | - | - | - |
| Cleric | 12 | 15 | 16 | 12 | 12 | 10 | 12 |
| Druid | - | - | 14 | - | 16 | 12 | 16 |
| Thief | 12 | 12 | 12 | - | 16 | 12 | - |
| Psionicist | * | * | * | * | * | * | * |

Humans: every class, unlimited. Defilers (elf 16, half-elf and human only), bards and traders are not DS1 PC classes.
- Availability equals the exe's race x class masks exactly (checked 2026-11-26 against classes.2da from `rules.py`).
- With DS1's level cap 9 the only limit that could bind is the **half-giant ranger (8)**. DS1 is not known to enforce racial level limits and the port does not; if it should, that is a new task. The "exceeding level limits" rule (+1 at prime 16-17 up to +5 at 24, p7) would lift it to 9 at prime 16 anyway.
