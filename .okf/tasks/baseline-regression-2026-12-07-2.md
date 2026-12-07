---
type: task
title: 'DS1 baseline regression: pickup_pile now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: ds2-portal-d2rg44-scenario.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [pickup_pile]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-07T06:42:45Z
---

# DS1 baseline regression on main (2026-12-07)

**Opened (mainbuild, 2026-12-07):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `pickup_pile`
- Merged since the previous baseline: ds2-portal-d2rg44-scenario
- Previous baseline: 2026-12-07 00:36:59 at main db508b1bff75378075d57656474902a6446cfb4b (incomplete (killed?): exit 1, 131 scenarios reported, no summary line)
- This baseline: 2026-12-07 01:42:45 at main d1064526d104e474de5eb59160f6137d2d3ea98c (155/156 passed in 779s (-j4), reruns 162s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.
