---
type: task
title: 'Two windowed DS2 scenarios crashed with 0xC0000409 at the same moment under -j4'
description: 'ds2_ending_movie and ds2_dscombat_steal_breath both died with exit 0xC0000409 4-6 s in, one second apart, with no FATAL line; both passed on rerun.'
status: draft
task_state: done
parent: ds2-shake-log-race-residual
priority: 4
size: S
depends_on: []
touches: [tools/harness.py]
verify_none: 'investigation only: a task-file result and a pitfalls.md entry, no game, tool or test change'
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

## Result (2026-12-11)
**Result:** cause named. The crashes came from machine-wide commit (virtual memory) exhaustion caused by parallel Stage A builds. Neither the scenarios nor the windowed mode caused them. Follow-ups are proposed below; nothing in `harness.py` was changed.

Evidence:
- `work/flaky.log` has no entry for `ds2_ending_movie` or `ds2_dscombat_steal_breath`. It records no exit codes, so it cannot show 0xC0000409 flakes. Grepping run reports for `3221226505` in every `harness/runs` (main plus the live worktrees) found 7 more: `creature_equipment` (main, 2026-11-26 14:04), `ui_journal_window` and `items_inventory` (ui-journal-window worktree, 12-10 11:59 and 12-11 01:23), and a cluster of 4 within 20 s in the creature-spell-pick-flaky-j4 worktree: `skill_dialog_pickpocket` 08:50:06, `skill_lockpick` 08:50:12, `skill_dialog_trap` 08:50:24, `sprite_palette_rg07` 08:50:26. Those 4 are DS1 runs with `video dummy` (hidden, not windowed), so the windowed DS2 mode is not the common factor.
- System log, `Microsoft-Windows-Resource-Exhaustion-Detector` event 2004 ("Windows successfully diagnosed a low virtual memory condition"): **04:30:05 and 04:31:08** (this task's two crashes started at 04:30:03 and 04:30:04 and died 4-6 s later) and **08:49:57** (the 4-crash cluster). There were 18 such events on 12-11 and one on 12-04. Every one names `python.exe` processes of about 2.8 GB as the top consumers (01:10 and 01:23 also show one at 21-30 GB).
- At the time of this check (11:24 local), 4 `build_ds2.py ab` / `a` runs were active at once. Each had a parent of 2.4-2.7 GB and 8 `multiprocessing` workers of 0.8-1.8 GB, about 50 GB together. Free commit was 10.5 GB of 96.7 GB (61.6 GB RAM). The ~2.5-2.8 GB parents match the 2004 event's top consumers. `build_game.py:50-53` caps workers at `min(8, cpu_count // 4)` per build and has no memory limit and no limit across builds.
- These crashes went past WER: no Application event 1000 and no dump in `%LOCALAPPDATA%\CrashDumps` for 12-08..12-11. HKLM `LocalDumps` is set, and it did write dumps for the 12-05..12-07 crashes (e.g. `ucrtbase.dll` c0000409 at 12-07 10:33:04). That fits an allocation failure leading to `abort()` (fail-fast) while commit was too low for WER to start or write a ~95 MB dump. A GemRB assert at normal memory levels does leave a dump.
- Not reproduced on purpose: filling the commit limit would crash the other workers' runs.

Follow-ups (proposed): [build-pool-commit-cap](/tasks/build-pool-commit-cap.md) (stops the cause), [harness-crash-low-memory-label](/tasks/harness-crash-low-memory-label.md) (labels such flakes so nobody debugs them as scenario bugs). Pitfall added to `.okf/project/pitfalls.md`.