---
type: task
title: 'DS1: give Invisibility to Undead, Protection from Evil and Shillelagh their effects'
description: 'Cilla''s cleric book has three level-1 spells written as castable stubs (spells.NONE). Port their DS conditions (24, 38) and the conjured club.'
status: draft
task_state: in-progress
parent: ds1-default-party-powers-spells
priority: 7
size: M
depends_on: []
touches: [tools/spells.py]
tags: [ds1, spells, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1: three level-1 priest spells with no effect

**Opened (agent, 2026-12-10):** follow-up of [ds1-default-party-powers-spells](/tasks/ds1-default-party-powers-spells.md). DS1's default party (Cilla) knows every level-1 priest spell, so `spells.SPELLS` now writes all of them; three are `NONE` (castable, nothing happens) because their DS effect has no port:
- Invisibility to Undead 75 (catalogue eff 24): needs undead told apart (Hold Undead 32 has the same gap).
- Protection from Evil 77 (eff 38, 3 rounds a level): DS condition 38, find what DSUN.EXE's combat rules give it (AC/saves vs evil?).
- Shillelagh 80 (4 rounds + 1 a level, self): a conjured or enchanted staff/club.
Also check the 2e-reading picks made there against DSUN.EXE: Shield 10 (set AC 4 for 5 rounds a level; DS eff 46), Curse 71 (-1 to hit and saves, no save, area 200 hitting everyone), Remove Fear 78 (ends panic), Magical Stone 76 (1d4 magic).

## Done when
Each of the three has its DS effect (or a documented reason it cannot), checked in a scenario.
