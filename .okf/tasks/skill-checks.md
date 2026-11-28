---
type: task
title: 'Skill checks'
description: 'Use IE skill checks where DS scripts and objects allow them, so skill points matter in the port.'
status: draft
task_state: open
priority: 2
size: L
depends_on: [/tasks/ds1-party-chargen.md]
touches: [tools/translate/core.py, tools/translate/dlgbuild.py, tools/translate/actions.py, tools/doors.py]
tags: [rules, translator, skills]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T05:00:00Z
---

# Skill checks

## Goal
User request (2026-11-26): add skill checks wherever the port can, so skill points do something. Fits [Rules closer to BG1/BG2](/ideas/bg2-like-rules.md) (skill-point choices).

## Approach
- Survey where DS tests the party in GPL (stat/field conditions, RAND rolls on locks, traps, hidden objects, persuasion-like dialog branches) and where IE has a native mechanism: lock difficulty and trap detection/removal on ARE doors, containers and trap regions; `CheckSkill`/`CheckSkillGT` triggers in dialog replies and scripts (open lock, find traps, pick pockets, stealth, lore).
- Pick a mapping for each kind and record it as a decision; keep DS's original outcome reachable when no one has the skill (no dead ends).
- Translate: generated triggers/locks in `core.py`/`dlgbuild.py`/door building.

## Done when
At least one lock or trap and one dialog branch use a skill check; scenarios cover skill high and low (needs a custom party, see [Harness: custom parties](/tasks/harness-custom-party.md)); all scenarios pass.

## Depends on
- [DS1 party creation](/tasks/ds1-party-chargen.md): skill points are assigned there.
