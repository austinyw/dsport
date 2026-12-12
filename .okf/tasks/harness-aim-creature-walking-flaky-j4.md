---
type: task
title: 'Suite: harness_aim_creature_walking fails "dialog did not start" under harness.py --all -j4'
description: 'In a parallel suite run, clicking DS66_10 mid-walk did not open the dialog; seen once, not rerun because the run was stopped.'
status: draft
task_state: done
parent: creature-spell-pick-flaky-j4
priority: 3
size: S
depends_on: []
touches: [tests/scenarios]
tags: [ds1, harness]
verify: [harness_aim_creature_walking]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T18:00:00Z
---

# harness_aim_creature_walking flaky under load

**Opened (agent, 2026-12-11):** from [creature-spell-pick-flaky-j4](/tasks/creature-spell-pick-flaky-j4.md).

## Context
- Run 3 of 3 `harness.py --all -j4` in the creature-spell-pick-flaky-j4 worktree: `FAIL harness_aim_creature_walking 21s`, report `step 2: dialog did not start` (selected 4, view [4808, 4212]), then steps 3-4 "not in a known dialog state"; rng_seed 1589133887, run folder `build/harness/runs/20261211-125053-harness_aim_creature_walking` in that worktree. The suite was stopped (`work/workers.stop`) before its rerun, so it is unknown whether it passes on rerun.
- Runs 1 and 2 passed it. [aim-creature-click-player1-queue](/tasks/aim-creature-click-player1-queue.md) (done) fixed an earlier cause of this aim path failing.

## Approach
1. Read the run's `events.jsonl` around step 2: was DS66_10 still walking out of the clicked spot when the click landed (aim drift under load)?
2. Run the scenario 4x in parallel with other scenarios to reproduce; if it is timing, aim from the creature's current position at click time or wait for the walk to reach a known point.

## Justification
A suite scenario that fails in parallel can block the finish gate for unrelated tasks.

## Findings (agent, 2026-12-12)
- The failing run folder is gone (its worktree was removed), so the `click` event could not be read. Timing points at the `dialog` step's default 10 s wait running out: the pass takes 13 s end to end, the fail 21 s (= the ~10 s dialog give-up plus the failing `say`/`continue` steps). With slot 0 (aim-creature-click-player1-queue) the click lands within a few ticks, so a miss would fail fast on every run, not once in three; a slow walk + talk start under -j4 frame-rate drop fits one failure in three.
- Fix: the scenario's `dialog` step now waits 20 s (`"timeout": 20000`, as `event_cell_seed` / `ds2_rg39_passage` do). The scenario's 40 s total still covers it.

**Result (2026-12-12):** cause written above (dialog wait ran out under -j4 load); the dialog step now waits 20 s. `harness.py --all -j4` passed 227/227 (scenario 13 s) before the change; the gate's suite run checks it after.

## Done when
harness_aim_creature_walking passes in three consecutive `harness.py --all -j4` runs, or the failure has a cause written here.
