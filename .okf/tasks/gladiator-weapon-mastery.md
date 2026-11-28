---
type: task
title: 'Gladiator weapon mastery'
description: 'Model the Dark Sun gladiator benefits the port lacks: no non-proficiency penalty with any weapon, and check DS1 for the armor-optimization AC bonus and unarmed bonus.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/rules.py, tools/actors.py, tests/scenarios/rule_tables.json, .okf/gameplay/character-rules.md]
tags: [rules, gladiator, proficiencies]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:45:00Z
---

# Gladiator weapon mastery

## Goal
Found by [2e rules into OKF](/tasks/2e-rules-extract.md): a 2e gladiator is proficient with every weapon (never a non-proficiency penalty) and may specialize in any number of weapons (CS p24, [Gladiator and psionicist rules](/reference/2e-dark-sun/class-rules.md)). The port's gladiator is a fighter kit with clskills NO_PROF like other classes.

**Result (2026-11-28):** DS1 has no proficiencies (no penalty for anyone), so the 2e rule is kept the GemRB way: kitlist ABILITIES `CLABGLAD` applies 1 star in every weapon at level 1 and AC -1 at level 5 (DS1's gladiator AC bonus, also without armor); no unarmed bonus (DS1 has none). Gladiator monsters get 1 star per carried weapon. GemRB reads NO_PROF per class only, so a kit cannot change it. Details in [Character rules](/gameplay/character-rules.md).

## Approach
- Check what DSUN.EXE does for gladiators (opends notes; the exe stays authoritative) before changing anything.
- If DS1 has it: give the gladiator kit a NO_PROF of 0 (or the engine equivalent) and record the result; AC +1 per 5 levels in armor and +4 unarmed only if DS1 implements them.

## Done when
A `rule_tables` expect shows an unproficient gladiator gets no to-hit penalty (or the concept records that DS1 has none of this), and all scenarios pass.
