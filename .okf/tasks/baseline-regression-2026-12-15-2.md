---
type: task
title: 'DS1 baseline regression: dialog_self_move now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: dlg-token-replies-unset.'
status: active
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/dialog_self_move.json]
tags: [testing, regression, baseline]
verify: [dialog_self_move]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-15T22:21:58Z
---

# DS1 baseline regression on main (2026-12-15)

**Opened (mainbuild, 2026-12-15):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `dialog_self_move`
- Merged since the previous baseline: dlg-token-replies-unset
- Previous baseline: 2026-12-15 15:32:04 at main 2946e8981ece67c614f2ab37641634c63b6fb5dd (270/270 passed in 1397s (-j4, 12 lib))
- This baseline: 2026-12-15 17:21:58 at main 64100a99225e476fc02dcd0812a7cf3d0b90d78d (270/271 passed in 1398s (-j4, 12 lib), reruns 98s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. Find why `dlg-token-replies-unset` broke it (or revert it in the worktree and re-run `tools/harness.py <scenario>`).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result
- `dlg-token-replies-unset` (`ab98d655`) made `SetToken` instant (`IE_DLG_IMMEDIATE`), so Notaku's `G1570001` transitions no longer needed stale-write clone states `s822`/`s114` and now jump directly to shared menu `s139` with the same replies (`[10] <L157S00>`, `[71] <L157S02>`). Updated `tests/scenarios/dialog_self_move.json` to match `<L157S00>` and `<L157S02>` by reply text instead of stale hardcoded indices `0` and `48`; DS1 finish gate passes (15/15).
