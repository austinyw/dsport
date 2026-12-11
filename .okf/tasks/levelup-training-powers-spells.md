---
type: task
title: 'Level-up: offer DS1's Training picks (new psionic powers and spells)'
description: 'DS1 shows a Training box at a level-up that offers new spells or psionic powers to pick (manual p5); the port's level-up window (DSLevelUp) raises levels, HP, THAC0, saves, lore, proficiencies and thief skills but offers no new power or spell.'
status: draft
task_state: proposed
parent: rules-level-up-all-classes
priority: 4
size: M
depends_on: [rules-level-up-all-classes]
touches: [gemrb/GUIScripts/darksun/DSLevelUp.py, gemrb/GUIScripts/darksun/DSPsionics.py, tests/scenarios]
tags: [rules, psionics, spells, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T13:00:00Z
---

# Level-up: offer DS1's Training picks (new psionic powers and spells)

**Proposed (agent, 2026-12-11):** found while working [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md).

## Context
- [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md) "Level-up" row: DS1 levels automatically and then offers picks in a Training box; the port took BG2's screen, with the DS picks still open.
- A psionicist who reaches level 9 keeps the three powers it started with; DS1's rule for how many powers a level gives is not in the concepts yet ([Psionics](/gameplay/psionics.md)).

## Do
- Find DS1's powers-per-level and spells-known rules (DSUN.EXE, the manual), add a Powers (and Spells, if DS1 gives picks) button to the level-up window, and check them in the levelup_* scenarios.

## Justification
Without it a psionicist or wild talent never learns a new power after creation.
