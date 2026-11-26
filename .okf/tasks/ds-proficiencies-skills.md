---
type: task
title: 'Proficiencies and thief skills'
description: 'BG1/BG2 skill model for the darksun game type: weapon proficiency slots per class and thief skill points for thief classes only.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/ds-rule-tables.md]
touches: [tools/rules.py, tools/items.py, tests/scenarios/rule_tables.json]
tags: [chargen, rules, skills]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
---

# Proficiencies and thief skills

## Goal
User decision (2026-11-26): skills follow BG1 and BG2, thief skills plus weapon proficiencies.
- Fighter classes get the most proficiency slots.
- Only thief-type classes get thief skill points to put into thief skills.
- Everyone else gets a few slots for one weapon, capped at low levels of skill (BG2 limits).

Result (2026-11-26): tools/rules.py writes weapprof/profs/profsmax/wspecial/wspatck/skills/skilldex/skillrac (12 DS weapon proficiencies, 2e slot rates, caps fighter 5 / ranger 2 / others 1, thief points only for thief classes); weapon ITMs name their proficiency stat (0x31). rule_tables checks the tables and the engine skill bonuses. Creatures still have 0 stars: [cre-proficiencies](/tasks/cre-proficiencies.md).

## Context
GemRB's native tables (weapprof.2da, profs.2da/profsmax.2da, skillrac.2da, skilldex.2da, clskills.2da and friends; check `doc/en`). DS weapons come from [Item conversion](/conversion/item-conversion.md): map their weapon types onto proficiency columns. [Skill checks](/tasks/skill-checks.md) builds on this.

## Done when
Per-class slot counts and caps load; a pregen fighter, thief and cleric each show the expected proficiency/skill limits in a scenario or script check.

## Depends on
- [DS rule tables](/tasks/ds-rule-tables.md): class IDs.
