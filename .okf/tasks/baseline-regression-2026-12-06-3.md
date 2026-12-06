---
type: task
title: 'DS2 baseline regression: ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 2 scenario(s) that passed before; merged since: ds2-spell-durations-exe, sprite3d-thrikreen-model-rework, touches-scenario-dir-new-file.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T20:33:00Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `ds2_death_give`, `ds2_journal_end`
- Merged since the previous baseline: ds2-spell-durations-exe, sprite3d-thrikreen-model-rework, touches-scenario-dir-new-file
- Previous baseline: 2026-12-06 14:48:42 at main c80f141dd0cf6890791c882d09513c11f6541139 (23/23 passed in 351s (-j4))
- This baseline: 2026-12-06 15:33:00 at main 2ea547332dac54047119e63a9dbf8d258a6d05a6 (21/23 passed in 602s (-j4), reruns 648s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
