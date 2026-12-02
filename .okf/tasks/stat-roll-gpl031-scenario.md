---
type: task
title: 'Scenario for the gpl031 STAT_ROLL (halfling, CHA)'
description: 'The halfling''s CHA STAT_ROLL in G0310001 sits in the non-halfling branch, which is only built once race tests translate.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/race-field-tests.md]
touches: [tests/scenarios/stat_roll_halfling.json]
tags: [testing, skills, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Scenario for the gpl031 STAT_ROLL (halfling, CHA)

## Goal
Cover the STAT_ROLL(gname[5], 1, 5) (CHA, difficulty 1 -> DC 11) in the halfling's talk handler (`G0310001`, region 1A).

**Result (2026-12-02):** `stat_roll_halfling` passes (8/8): with the default party (no halfling) the greeting is s6 "Go away!" -> s58 menu; "I assure you that I mean no harm." with CHA 10 everywhere -> s148 (DTG0310001 = 58004, sets L031F03, EXIT), with Player3 alone at CHA 11 -> s145 (58003) -> s146 "Forgive my rudeness." (145001). It fails with `stat_roll_formula`'s DC raised by one (the CHA-11 branch, 6/8) and lowered by one (the CHA-10 branch). DS206 is spawned and given G0310001 as in `race_halfling`. The same CHA check recurs in s60 and three more menus of G0310001 (same formula, not separately covered).

## Context
Split from [stat-roll-scenarios](/tasks/stat-roll-scenarios.md). The check sits in the non-halfling branch (`gpl031@02e6`, "I assure you that I mean no harm."), behind the race test `obj_special(0x25).20 == 6`, which is assumed true today, so only the "fellow halfling" branch is built. Blocked by [race-field-tests](/tasks/race-field-tests.md).

Pattern to copy: `tests/scenarios/stat_roll_dagger.json` (set every member's stat with `GemRB.SetPlayerStat(n, 42, v)`, tell the branches apart with the `DTG0310001` trace var). Rules: [Skill checks](/decisions/skill-checks.md).

## Done when
With a non-halfling party, the scenario takes both branches of the CHA check (all members at CHA 10, then one at 11) and fails when `stat_roll_formula`'s DC is shifted by one.

## Depends on
- [race-field-tests](/tasks/race-field-tests.md)
