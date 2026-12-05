---
type: task
title: 'ds2_intr_speech fails under harness --all --ds2 -j4 but passes alone'
description: 'The finish-suite-gate run saw ds2_intr_speech fail its first run and its rerun in the parallel DS2 suite, then pass 5/5 alone; main baseline passed it. Make it robust so the suite gate does not refuse merges on it.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/ds2_intr_speech.json]
tags: [testing, ds2, flaky]
verify: [ds2_intr_speech]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T14:20:00Z
---

# ds2_intr_speech fails under harness --all --ds2 -j4 but passes alone

**Result (agent, 2026-12-05):** done. The failing expect followed `SetGlobal("DSTINTR",...)` run as Player1 with a fixed 500 ms `time`, queued behind the 2 s `move`; under `-j4` load the action had not run yet. The scenario now waits with `{"until": "Global(\"DSTINTR\",\"GLOBAL\",1)", "timeout": 15000}` before the expect (DSTINTR starts at 0, so the until cannot pass early). `harness.py --all --ds2` x3 in the worktree: ds2_intr_speech PASS 3/3 (23-26 s). Other failures in those runs: ds2_death_give and ds2_journal_end (also failing in main's baseline) and ds2_fight_over, flaky in runs 1-2 (follow-up [ds2-fight-over-tn5509-flake](/tasks/ds2-fight-over-tn5509-flake.md)). Run 3 on the final commit failed only main's baseline failures.

**Opened (agent, 2026-12-04):** seen while verifying [finish-suite-gate](/tasks/finish-suite-gate.md), whose change cannot affect a scenario.

## Context
- Worktree `harness.py --all --ds2` (2026-12-04 ~14:00, while main's DS2 baseline ran at the same time): `ds2_intr_speech` FAIL 4/5 twice (first run and rerun 1), failing expect "Player1's actions run in D2RG33 while the line plays". Alone right after: PASS 5/5 in 20 s. Main's baseline of 14:04 passed it.
- Since finish-suite-gate, a failure not in main's baseline refuses the merge, so a parallel-only flake now blocks every branch that touches the build or tests.

## Approach
1. Run it a few times under `--all --ds2 -j4` (and with a second game running) to see how often it fails; read the run reports.
2. Find the wait that is too tight (a fixed step count / time vs the line's playing state) and make it wait on the condition instead.

## Done when
- `ds2_intr_speech` passes in three consecutive `harness.py --all --ds2` runs.
