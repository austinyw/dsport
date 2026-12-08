---
type: task
title: 'DS2 baseline regression: ds2_exit_d2rg01 now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: ds2-ask-yes-no-assigned.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_exit_d2rg01]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-08T02:46:47Z
---

# DS2 baseline regression on main (2026-12-07)

**Opened (mainbuild, 2026-12-07):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_exit_d2rg01`
- Merged since the previous baseline: ds2-ask-yes-no-assigned
- Previous baseline: 2026-12-07 21:13:40 at main ceb164c75b8e9629825883aca713b160cc80c20f (29/29 passed in 179s (-j4, 1 lib))
- This baseline: 2026-12-07 21:46:47 at main 4e222ab8190a6f19cf73a7d21ee05c847990d51c (29/30 passed in 196s (-j4, 1 lib), reruns 31s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find why `ds2-ask-yes-no-assigned` broke it (or revert it in the worktree and re-run `tools/harness.py --ds2 <scenario>`).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
