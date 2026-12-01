---
type: task
title: 'Scenarios for STAT_ROLL and rolled ability checks'
description: 'STAT_ROLL (stat_roll_formula) and rolled ability checks (_ability_roll_cmp) have no scenario; add one site of each, starting with Dagger''s STR check in G1350001.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tests/scenarios/stat_roll_dagger.json, tests/scenarios/ability_roll_chains.json, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, skills, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Scenarios for STAT_ROLL and rolled ability checks

## Goal
Make a scenario fail when the STAT_ROLL or rolled-ability translation in [Skill checks](/decisions/skill-checks.md) breaks.

**Result (2026-12-01):** `stat_roll_dagger` (G1350001, STR DC 11) and `ability_roll_chains` (Jasmine's chains G0760063, rolled STR, DC 10) pass, and both fail with either DC raised by one (mutation). Dagger is spawned by the scenario (D1C00198/D1C00202 + SetDialog, as GPL 133's encounter does). The harness's trigger evaluation now maps `LastTalkedToBy` to Player1 (DSHarness.Eval), which Dagger's gendered greeting needed.

## Context
Split from [skill-check-scenario-gaps](/tasks/skill-check-scenario-gaps.md) (item 3); found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md).

- **gpl031 is not testable as is**: its STAT_ROLL(gname[5], 1, 5) (CHA) sits in the halfling's non-halfling branch (`@02e6`, "I assure you that I mean no harm."). The translator assumes the race test `('special', 37).20 == 6` true (see the TODO header of `G0310001.d`), so only the "fellow halfling" branch is built and the CHA check never reaches a dialog.
- **gpl135 (Dagger, STR, difficulty 1 -> DC 11)** is built: `G1350001` s8 ("Dagger is") goes to s9 "unimpressed" (sets `L135F11` = 1) when every `CheckStatGT(PlayerN,10,36)` is false, else to s15 "impressed". The trace var `DTG1350001` tells the branches apart (8001 vs 8002). Path: a fresh talk to DS202 with DS198 in the area and alive, `GF494` = 0, `GF317` = 0 -> s4/s5 -> s6 menu -> "No, Dagger! You invade my territory!" -> s8. DS198/201/202 are not ARE actors in D1RG09: find what spawns them (D1RG09 init units and `DS201.baf`/`DS202.baf`), and block any in-sight greeting (`TL202`) from `pre_globals`.
- gpl151 STAT_ROLL(gname[5], 2, 5) is a second CHA site (DC 16).
- Rolled ability checks (`(RAND(m)+b) op (ability+c)`, evaluated at the median): pick one built site with `grep -n "CheckStatGT(Player1,[0-9]*,4[0-2])" work/ds1/src/dlg/*.d` and trace it back to a `RAND(` in the GPL.

## Approach
Set every party member's ability with `GemRB.SetPlayerStat(n, 36, v)` (36 STR, 42 CHA) just under and then at the DC, and expect the matching branch (trace var or the flag the branch sets).

## Done when
A scenario covers one STAT_ROLL site and one rolled ability site, both branches each, and fails when the DC in `stat_roll_formula` / `_ability_roll_cmp` is shifted by one.

## Depends on
- None
