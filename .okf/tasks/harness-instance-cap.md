---
type: task
title: 'Harness: machine-wide cap on running GemRB instances'
description: 'Each harness.py --all runs 4 GemRB instances and five workers run it at once; cap the total across all sessions with a semaphore inside harness.py and calibrate the number.'
status: draft
task_state: in-progress
priority: 1
size: M
depends_on: []
touches: [tools/harness.py, tools/paths.py, .okf/testing/scenario-format.md]
tags: [harness, flaky, workflow, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Harness: machine-wide cap on running GemRB instances

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- About 20 tasks since 2026-12-02 patched single scenarios that fail "under load" (the *-flaky tasks); 43% of done worker runs mention load or flakes. The load is ours: up to 5 workers x 4 GemRB plus main's baseline plus builds, with no shared limit.
- Machine (2026-12-04): Ryzen 9 9950X3D, 16 cores / 32 threads, 62 GB RAM, Radeon integrated graphics listed first. A GemRB instance holds about 550-680 MB, so RAM allows 60+: the limit is CPU and possibly the GPU ([paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md)). It has to be measured.

## Approach
1. In `harness.run()`, around the GemRB process: take one of N slot locks in a machine-wide folder (main checkout's `work/gemrb-slots/slot<k>.lock`, found through `paths.MAIN` so every worktree shares it), held with the OS lock `buildlock.py` uses (dropped when the process dies, no stale files). Waiting time does not count against the scenario's timeout. Single runs, `--all`, `--ds2` and main's baseline all pass through it; `--manual` / `--keep-open` do not wait. No new entry script: agents already test only through `harness.py`.
2. N from `DS_GEMRB_SLOTS`, else a default in `paths.py`. Print "waited 42 s for a slot" in the report when it happened.
3. Calibrate on an idle machine: full DS1 suite 3 times each at N = 4, 8, 12, 16 with `-j N`; record wall time, failures and rerun-passes. Then repeat the best two while `build_game.py ab` runs in another worktree. Default = the highest N with no failure and no rerun-pass in all runs. Write the table into `.okf/testing/`.
4. If builds still disturb runs at that N, make `build_game.py`'s heavy stages take slots too (weight to measure).

## Done when
- Two `harness.py --all -j 8` started together never have more than N GemRB processes alive (checked by a small script that samples the process list), and the calibration table is in the bundle.
- [esc-menu-fullscreen-exit-flaky-j4](/tasks/esc-menu-fullscreen-exit-flaky-j4.md) is rechecked under the cap and closed or kept with fresh evidence.
