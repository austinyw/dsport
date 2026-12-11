---
type: task
title: 'DS1 baseline regression: dialog_event_cell_row now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: difficulty-player-accuracy.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/dialog_event_cell_row.json, tests/scenarios/dialog_event_cell.json]
tags: [testing, regression, baseline]
verify: [dialog_event_cell_row, dialog_event_cell]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-11T18:51:05Z
---

# DS1 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `dialog_event_cell_row`
- Merged since the previous baseline: difficulty-player-accuracy
- Previous baseline: 2026-12-11 13:05:03 at main b02aec48d06d3e413721941c01d7a2001a08cd36 (215/215 passed in 1110s (-j4, 11 lib))
- This baseline: 2026-12-11 13:51:05 at main 1982a173c85954a79218cf5717ebe69eeb969a76 (215/216 passed in 1112s (-j4, 11 lib), reruns 156s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. Find why `difficulty-player-accuracy` broke it (or revert it in the worktree and re-run `tools/harness.py <scenario>`).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result

**Result (2026-12-11):** a start-setup race in the scenario, not a game bug. The run that failed opened the worshippers' other greeting S127D5F5 (`GF481 = 0` branch, DS63.baf:218) during the setup, because `start.globals` (`GF481 = 1`) lands 1.5 s after the jump; the later talk then never reached `S1271761` (trace var mismatch on all 3 choices). difficulty-player-accuracy only shifted load timing. D1RG28's init arms `TL63 = 2` only while `GF481 = 0`, so `GF481` alone in `pre_globals` left the greeting unarmed (6/6 failures, DS10's `S1192AC9` opened instead). Fix in both `dialog_event_cell_row` and its twin `dialog_event_cell`: `pre_globals {GF481: 1}` plus `TL63: 2` in `globals`. Check: each scenario run alone 3x after the fix, 6/6 PASS, run.log loads `s1271761.dlg` and no trace mismatch. Pitfall added to pitfalls.md.
