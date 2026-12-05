---
type: task
title: 'bout_pacing checks pacing again, in a way dice cannot break'
description: 'bout-pacing-flaky removed the expects that proved the bout lasts more than a round; restore a pacing check that holds for any dice.'
status: draft
task_state: in-progress
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/bout_pacing.json]
tags: [testing, combat, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# bout_pacing checks pacing again, in a way dice cannot break

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- Commit 270f66b (bout-pacing-flaky) deleted "the bout is still on after one round" and "Celgor still stands", and lowered the rampager's `min_count` from 4 to 1, because dice decide. The scenario for [combat-pacing](/tasks/combat-pacing.md) ("combat ends almost instantly") now only checks AC, Luck and the damage cap.
- A pinned seed is not available (corrected 2026-12-04): the scenario key `"seed"` only spreads runs by skipping rolls after GemRB's clock-based seeding, and the seed hook that would make dice repeatable was declined (harness-rng-pin, upstream-rng-seed). The check has to hold for any dice.

## Approach
Test the pace, not who wins:
- Take the kill out of the dice: in the scenario raise Celgor's and the rampager's hit points (an action or `py` step before the bout) so neither can die inside the measured window whatever is rolled.
- Measure a fixed window of two rounds (12 s game time) from the `combat` events: the rampager makes between 2 and 6 attack rolls on Celgor, no single hit exceeds 12 (2d6, the cap already checked), and `DSBOUT` is still 1 at the end of the window. Before the combat-pacing fix the bout was over in about 9 s with 15-18 damage hits, so this fails on the old behaviour.
- Then restore the hit points or kill the foes as arena_opening does, so the bout still ends and the rest of the scenario runs.
- Say in `about` that the window checks are the pacing proof and must not be dropped for flakiness: widen the attack-count band with evidence instead.

## Done when
`bout_pacing` passes 10 times in a row (5 alone, 5 inside `--all`) with the window checks, and fails when `Suppress Extra Difficulty Damage` is turned off in the build.
