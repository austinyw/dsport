---
type: task
title: 'DS2 baseline regression: ds2_allegiance, ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 3 scenario(s) that passed before; merged since: pdf-index-root-folder, upstream-savegame-args-fix, arena-stage2-until-flaky, ds2-journal-end-temple-quest, read-first-pitfalls-usage, receipt-new-module-scope.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T08:26:53Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `ds2_allegiance`, `ds2_death_give`, `ds2_journal_end`
- Merged since the previous baseline: pdf-index-root-folder, upstream-savegame-args-fix, arena-stage2-until-flaky, ds2-journal-end-temple-quest, read-first-pitfalls-usage, receipt-new-module-scope
- Previous baseline: 2026-12-06 01:40:52 at main d36d9298f519e3d9659280e20a5d7628954ae86f (20/20 passed in 311s (-j4))
- This baseline: 2026-12-06 03:26:53 at main 349ba0d468779ff9b9edf5f46e764230f6f7fee9 (17/20 passed in 617s (-j4), reruns 800s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
