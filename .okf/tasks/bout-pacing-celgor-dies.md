---
type: task
title: 'bout_pacing fails about 1 run in 3: the rampager outlives Celgor''s spells and kills him'
description: 'On main after spell-area-size-check, bout_pacing failed "the rampager dies" and "Celgor survives" in 3 of 6 single runs (with and without the spell-hit-animations override files): Celgor''s spells did 120 damage, the rampager lived and a critical for 18 killed him.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/spells.py, tests/scenarios/bout_pacing.json]
tags: [spells, combat, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# bout_pacing fails about 1 run in 3

## Goal
Find out whether the arena bout outcome is as DS1 has it: does Celgor reliably win in DS1 (then the port's rampager HP, Celgor's spell choice/ranges or the rampager's damage are off), or is losing possible in DS1 too (then the expects should not require his win).

## Context
- Found in spell-hit-animations (2026-12-03), on the worktree's build of main 2e1dfd3 (spell-area-size-check merged: a cone's range is now its reach). Sequential `harness.py tests/scenarios/bout_pacing.json`: 3 FAIL out of 6 runs; with the spell-hit-animations files (damage.2da, silent hit WAVs) removed from the override, 1 FAIL out of 3, so not caused by that task.
- A failing run (rng_seed 1107499718): spell damage without attacker 43, 29, 31, 3, 17 (on the rampager and sligs), the rampager survived, then `Rampager -> Defiler: Critical Hit (18)`, Celgor's full 18 HP.
- [bout-pacing-flaky](/tasks/bout-pacing-flaky.md) (dice, shared seed), [harness-rng-pin](/tasks/harness-rng-pin.md) (no replayable seed yet), [spell-area-size-check](/tasks/spell-area-size-check.md).

## Done when
`bout_pacing` passes in three `harness.py --all` runs in a row without reruns, with expects that match DS1.

## Seen again (2026-12-03, ship-fullscreen-fixes)
- Same two expects failed in `harness --all -j4` (and its rerun) on the new `ship-install` (0.9.5 + fullscreen fixes). Single runs: 3 of 7 passed on `ship-install`, 6 of 8 on `test-playsequence-missing-anim-install` (0.9.5 without the fullscreen fixes). Not caused by GemRB's video code; the bout is still dice-dependent on main.
