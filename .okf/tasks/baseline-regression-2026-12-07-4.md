---
type: task
title: 'DS2 baseline regression: ds2_exit_d2rg01 now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: ds2-ask-yes-no-assigned.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/ds2_exit_d2rg01.json]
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

## Result (Claude, 2026-12-07)
- Caused by ds2-ask-yes-no-assigned, as intended: S0304D5A "Take the road to Tyr?" is a stored `SET(lflag, ASK_YES_NO())` prompt and now offers Yes (transition 15) / No (20). `ds2_exit_d2rg01` still pressed continue ("no continue/end on this page", then stuck in the dialog, 1/4 expects). That task's gate ran the smoke set and its own scenario, not this one.
- Fix: the scenario answers `{"say": "Yes"}` (about text says why). On this worktree's DS2 build: PASS 4/4 (GF083 0->1, GN022 0->256, D2RG32 reached). Gate `--ds2`: 13/13. The DS2 baseline lost nothing else (29/30).
