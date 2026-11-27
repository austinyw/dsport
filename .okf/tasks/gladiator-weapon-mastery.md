---
type: task
title: 'Gladiator weapon mastery'
description: 'Model the Dark Sun gladiator benefits the port lacks: no non-proficiency penalty with any weapon, and check DS1 for the armor-optimization AC bonus and unarmed bonus.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/rules.py, .okf/gameplay/character-rules.md]
tags: [rules, gladiator, proficiencies]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:45:00Z
---

# Gladiator weapon mastery

## Goal
Found by [2e rules into OKF](/tasks/2e-rules-extract.md): a 2e gladiator is proficient with every weapon (never a non-proficiency penalty) and may specialize in any number of weapons (CS p24, [Gladiator and psionicist rules](/reference/2e-dark-sun/class-rules.md)). The port's gladiator is a fighter kit with clskills NO_PROF like other classes.

## Approach
- Check what DSUN.EXE does for gladiators (opends notes; the exe stays authoritative) before changing anything.
- If DS1 has it: give the gladiator kit a NO_PROF of 0 (or the engine equivalent) and record the result; AC +1 per 5 levels in armor and +4 unarmed only if DS1 implements them.

## Done when
A `rule_tables` expect shows an unproficient gladiator gets no to-hit penalty (or the concept records that DS1 has none of this), and all scenarios pass.
