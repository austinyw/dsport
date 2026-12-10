---
type: task
title: 'Rules: make sure the port is at least as deadly as DS1 (nothing softened by BG defaults)'
description: 'Check the port against the decision "deadlier than BG for careless players": monster HP, damage, attacks and saves as in DS1, and no BG softening (difficulty damage scaling, max HP at level 1, free healing, easy resting).'
status: draft
task_state: done
verify: [monster_stats_ds1, difficulty_monster_tohit]
priority: 6
size: M
depends_on: [/tasks/rules-ds-vs-bg2-audit.md]
touches: [tools/creatures.py, tools/rules.py, gemrb/override, tests/scenarios]
tags: [rules, combat, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Rules: make sure the port is at least as deadly as DS1 (nothing softened by BG defaults)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Do
- Compare a sample of monsters' built CRE stats with `monsters.json` and the bestiary; check GemRB settings that soften combat (difficulty level effects, `MaxHP` at level 1, rest healing, death on 0 HP).
- Fix differences or record why they stay; a scenario per fix.

## Notes from finished tasks
- [combat-crit-no-double](/tasks/combat-crit-no-double.md) (2026-12-08): a natural 20 no longer doubles weapon damage (`itemdata.2da` CRITMULTI 1, both games), for monsters and the party alike. That makes a 20 less deadly than in BG, but it is DS1's and the PHB's rule (user decision 2026-12-06).
- [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md) (2026-12-08): DS1 rests only at fire rings and inns ("easy resting" is gone there); the rest still heals to full until the user decides DS1's cure-spell healing.

## Result (2026-12-10)
Nothing softened by BG defaults needed a fix: all 245 built DS1 monster CREs match `monsters.json` (HP from the character record, XP, saves; THAC0 never better and AC never worse than DS1; no clamp reached), and at Balanced the difficulty, luck, saves and regeneration knobs add 0. Every knob, with its value and source, is in the "Lethality check" section of [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md). New scenario `monster_stats_ds1` checks Chaero, a wyvern and a vrock live (HP, THAC0, AC, half-attacks, saves, luck) and the Balanced rows. Still softer than DS1, each with a task: rest heals to full (new proposed [rest-healing-ds1-decode](/tasks/rest-healing-ds1-decode.md)), free raising ([raise-dead-con-loss](/tasks/raise-dead-con-loss.md)), creature types and resistances ([monster-defenses-ds1-tables](/tasks/monster-defenses-ds1-tables.md)).

## Done when
The concept lists each checked knob with its value and source, and differences are fixed or justified.
