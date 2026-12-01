---
type: task
title: 'Strength gives no to-hit or damage bonus (demo strmod.2da)'
description: 'The build copies the GemRB demo''s strmod.2da, which has a single row: no creature or PC gets the 2e Strength to-hit/damage bonus. Write the 2e (DS) tables.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/rules.py, tools/build_game.py, tests/scenarios/]
tags: [rules, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T07:00:00Z
---

# Strength gives no to-hit or damage bonus (demo strmod.2da)

## Goal
Strength adds its 2e to-hit and damage bonus (PHB Table 1; DS allows Strength up to 24/25) for PCs and creatures, through GemRB's own `strmod.2da` / `strmodex.2da`.

## Context
- Found by [combat-pacing](/tasks/combat-pacing.md) (2026-12-01): `build/ds1/override/strmod.2da` comes from `D:\Downloads\gemrb\demo\override` (build_game.py copies the demo override first) and has one row (`14 0 0 0 10`). `Interface::GetStrengthBonus` reads rows by Strength value, so every Strength reads 0 (the table default). `strmodex.2da` is the demo stub too (no 18/xx rows).
- Columns (GemRB AbilityTables): TO_HIT, DAMAGE, BEND_BARS_LIFT_GATES, WEIGHT_ALLOWANCE; rows 0..MaximumAbility (25). Weight allowance matters for encumbrance too.
- [Character rules](/gameplay/character-rules.md), [2e rules extract](/tasks/2e-rules-extract.md) for the source table; native engine tables first ([Working rules](/project/working-rules.md)).

## Done when
`rules.py` writes `strmod.2da`/`strmodex.2da` from the 2e table, and a scenario checks a high-Strength attacker's damage bonus (e.g. a `combat` expect with `min_damage` above the weapon's dice) or reads the table back from GUIScript (`rule_tables`).
