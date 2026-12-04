---
type: task
title: 'bout_pacing checks pacing again, under a fixed RNG seed'
description: 'bout-pacing-flaky removed the expects that proved the bout lasts more than a round; restore them with a pinned seed.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/bout_pacing.json]
tags: [testing, combat, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# bout_pacing checks pacing again, under a fixed RNG seed

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- Commit 270f66b (bout-pacing-flaky) deleted "the bout is still on after one round" and "Celgor still stands", and lowered the rampager's `min_count` from 4 to 1, because dice decide. The scenario for [combat-pacing](/tasks/combat-pacing.md) ("combat ends almost instantly") now only checks AC, Luck and the damage cap.
- The harness can seed GemRB's RNG since [harness-rng-seed](/tasks/harness-rng-seed.md); see also harness-rng-pin.

## Approach
Pin a seed in the scenario, restore the three checks with values that seed gives, and add a sentence in `about` on what to do when a GemRB update shifts the rolls (re-pick the seed, do not drop the checks). If the seed cannot be pinned per scenario yet, depend on harness-rng-pin.

## Done when
`bout_pacing` passes 5 times in a row with the restored checks, and fails when `Suppress Extra Difficulty Damage` is turned off in the build.
