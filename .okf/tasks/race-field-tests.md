---
type: task
title: 'Translate PC race field tests'
description: 'GPL tests on the active PC''s race field (obj_special(0x25).20) are untranslatable and assumed true, so the other branch is never built; map them to party race triggers.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios/race_halfling.json, .okf/decisions/skill-checks.md]
tags: [translator, conditions, races]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Translate PC race field tests

## Goal
Translate `obj_special(0x25).20 op n` (the active PC's race) into IE race triggers, so both branches of a race test are built.

**Result (2026-12-01)**: `core.party_race_formula` maps `.20` / `.71.20` on the active PC to party-wide `Race(PlayerK, id)` (DS race code -> race.ids via `rules.RACES`; `< 8` becomes "no thri-kreen in the party"), following the scripts' intent where DSUN.EXE reads a race-less combat record (decision row in [Skill checks](/decisions/skill-checks.md)). All 10 DS1 race TODOs are gone; scenario `race_halfling` takes both branches of the halfling greeting. Follow-up: [dialog-switch-print-merge](/tasks/dialog-switch-print-merge.md).

## Context
Found by [stat-roll-scenarios](/tasks/stat-roll-scenarios.md): `core.py` has no race mapping (only `ABILITY_STAT` and `F_CLASS_BITS`), so the test is a TODO "field comparison ... assumed true" and the false branch is dropped.

Sites in the DS1 GPL (`grep -nE "obj_special\(0x25\)\.20 (==|<)" extract/ds1/gpl/*.gpl`):
- `gpl031@0x003b`: `.20 == 6`, the halfling's "fellow halfling" check (`G0310001`); its else branch holds a CHA STAT_ROLL ([stat-roll-gpl031-scenario](/tasks/stat-roll-gpl031-scenario.md)).
- `gpl080@0x08d7`: `.20 == 8`.
- `gpl203@0x101b`: `.20 < 8`.

Read first: [Skill checks](/decisions/skill-checks.md) (party-best and the PC-special fields), and the race table the pregens use (`tools/rules.py`, `tools/pregens.py`: DS race code -> GemRB race id).

## Approach
Add a race map next to `ABILITY_STAT` (DS race code -> IE `RACE` id from our `RACE.IDS`), then translate `==`/`!=` to `Race(PlayerN, id)` and ordered compares (`< 8`) to an OR of the matching races. Decide whether the "active PC" means Player1 or party-best, as the ability checks do, and write the choice into [Skill checks](/decisions/skill-checks.md). Compare TOO BIG / .d sizes against main after the change (see resume.md pitfalls).

## Done when
The three sites build without a race TODO, and a scenario takes each branch of one race test by changing a member's race.

## Depends on
- None
