---
type: task
title: 'Class progression tables (saves, THAC0, spell slots)'
description: 'The per-level tables classes.2da and clskills.2da name but tools/rules.py does not write yet: SAVE*, THAC0, MXSPL*, racial save bonuses.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/ds-rule-tables.md]
touches: [tools/rules.py]
tags: [chargen, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T16:30:00Z
---

# Class progression tables (saves, THAC0, spell slots)

## Goal
Result (2026-11-26): rules.py writes SAVE*, THAC0, MXSPL* and SAVEDWAR from the exe formulas (saves, THAC0) and the PHB (slots, above-9 saves); rule_tables runs LUCommon on them. Follow-up: [DS1 hit points and Constitution](/tasks/ds-hp-con-rule.md).

Write the progression tables the rule tables point at, with DS1 values where the exe or manual gives them and 2e values above level 9: SAVEWAR/SAVEPRS/SAVEWIZ/SAVEROG (classes.2da SAVE; psionicists use SAVEROG for now), THAC0 per class group, MXSPLWIZ/MXSPLPRS/MXSPLDRU/MXSPLRAN (clskills.2da; the manual's preserver and cleric tables equal the 2e PHB ones to level 9; DS1 rangers get cleric spells from level 8), the wisdom bonus spells table, and racial save bonuses (races.2da SAVE, now `*`: dwarves and halflings in 2e).

## Context
[Character rules](/gameplay/character-rules.md). Check which of these the GemRB core reads (thac0, saves on level-up are GUIScript: LUCommon) versus the GUIScripts, and the `ref/opends` rules-tables.md for exe-mined DS1 saves/THAC0.

## Done when
`rule_tables` (or a new scenario) checks a value from each table, and a level-up of a pregen-like PC through LUCommon gives the expected saves and HP.

## Depends on
- [DS rule tables](/tasks/ds-rule-tables.md)
