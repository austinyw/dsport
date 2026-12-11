---
type: task
title: 'Two windowed DS2 scenarios crashed with 0xC0000409 at the same moment under -j4'
description: 'ds2_ending_movie and ds2_dscombat_steal_breath both died with exit 0xC0000409 4-6 s in, one second apart, with no FATAL line; both passed on rerun.'
status: draft
task_state: proposed
parent: ds2-shake-log-race-residual
priority: 4
size: S
depends_on: []
touches: [tools/harness.py]
tags: [ds2, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T05:00:00Z
---

# Windowed DS2 0xC0000409 crash under -j4

**Opened (agent, 2026-12-11):** from [ds2-shake-log-race-residual](/tasks/ds2-shake-log-race-residual.md).

## Context
- Ten `harness.py --all --ds2 -j4` runs in the ds2-shake-log-race-residual worktree. In run 5, two windowed scenarios failed: `ds2_ending_movie` (run dir `20261211-043003-...`, 4 s) and `ds2_dscombat_steal_breath` (`20261211-043004-...`, 6 s). Both reports say `end: no done event (crash? exit code 3221226505)`, which is 0xC0000409 (fail-fast or a failed assert). Both passed on rerun ("flaky (failed in parallel, passed on rerun)").
- Neither `run.log` has a `FATAL`, `Assert` or Python traceback line. The last lines are ordinary resource loads (`fatigmod.2da` not found, `dssp143.spl` found).
- The other 9 runs had no failures. The worktree's runs dirs were left in place until the worktree is removed.

## Approach
1. Check `work/flaky.log` for earlier 0xC0000409 flakes of these two scenarios, or of any scenario.
2. If they recur: capture a crash dump (WER LocalDumps for gemrb.exe) or stderr, to tell a GemRB assert apart from a CRT fail-fast.

## Justification
Each such flake costs a rerun of minutes inside a gate run. Two processes crashing within one second of each other points to a shared cause (a resource or launch collision) rather than to either scenario.

## Done when
The cause is named with evidence, or `work/flaky.log` shows it does not recur over a week (then close it).
