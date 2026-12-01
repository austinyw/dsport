---
type: task
title: 'Scenario for the gpl151 STAT_ROLL (CHA, difficulty 2)'
description: 'Cover the second built STAT_ROLL site, CHA at difficulty 2 (DC 16) in G1510199, which tests the CHA stat and difficulty-2 entries that stat_roll_dagger does not.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/stat_roll_lie.json]
tags: [testing, skills, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Scenario for the gpl151 STAT_ROLL (CHA, difficulty 2)

## Goal
Cover `gpl151@0x0717` STAT_ROLL(gname[5], 2, 5): CHA at difficulty 2 -> DC 16 = party best `CheckStatGT(PlayerN, 15, 42)`, built in `G1510199` (region 23).

**Result (2026-12-01):** `stat_roll_lie` passes: CHA 16 on Player3 alone -> s8 (6002), CHA 15 everywhere -> s9 (6003). It fails with `stat_roll_formula`'s DC raised by one (the CHA-16 branch) and lowered by one (the CHA-15 branch). The speaker is DS196, spawned and given G1510199 by the scenario, as S152F918 does.

## Context
Split from [stat-roll-scenarios](/tasks/stat-roll-scenarios.md). `stat_roll_dagger` only covers STR at difficulty 1, so a wrong `STAT_ROLL_STAT` entry for CHA or `STAT_ROLL_MOD` entry for difficulty 2 goes unnoticed. Path in the GPL: the 0x0199 talk handler's menu -> "I'm travelling alone." -> "Alone? Why?" -> "My mission is secret." -> the CHA roll; on failure "Do you fight as badly as you lie?".

Find the speaker (an ARE actor or a spawned one; [stat-roll-scenarios](/tasks/stat-roll-scenarios.md) had to spawn Dagger and `SetDialog` him) and block any in-sight greeting from `pre_globals`. Pattern: `tests/scenarios/stat_roll_dagger.json`. Rules: [Skill checks](/decisions/skill-checks.md).

## Done when
A scenario takes both branches (all members at CHA 15, then one at 16) and fails when `stat_roll_formula`'s DC is shifted by one.

## Depends on
- None
