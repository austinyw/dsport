---
type: task
title: 'DS1 baseline regression: money_computed now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: gap-print-number, ds2-level1-priest-spell-effects, turnaround-ds1-00215-market-stall, turnaround-ds1-00219-market-stall, turnaround-ds1-00224-market-stall, art-portraits-qwen, turnaround-ds1-00229-broken-statue.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/money_computed.json]
tags: [testing, regression, baseline]
verify: [money_computed]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-14T23:31:54Z
---

# DS1 baseline regression on main (2026-12-14)

**Opened (mainbuild, 2026-12-14):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `money_computed`
- Merged since the previous baseline: gap-print-number, ds2-level1-priest-spell-effects, turnaround-ds1-00215-market-stall, turnaround-ds1-00219-market-stall, turnaround-ds1-00224-market-stall, art-portraits-qwen, turnaround-ds1-00229-broken-statue
- Previous baseline: 2026-12-14 14:46:07 at main 4f30866d3def8d9c4cf3ae3c7ef5468ef7ec5613 (268/268 passed in 1399s (-j4, 12 lib))
- This baseline: 2026-12-14 18:31:54 at main 5fe9dc0e7b2c2af943c55de464a1f04591aa89e9 (268/269 passed in 1405s (-j4, 12 lib), reruns 29s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (gap-print-number, ds2-level1-priest-spell-effects, turnaround-ds1-00215-market-stall, turnaround-ds1-00219-market-stall, turnaround-ds1-00224-market-stall, art-portraits-qwen, turnaround-ds1-00229-broken-statue). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result
- Done (2026-12-15): `gap-print-number` added `self.num_vars` to `keep_read_resets` in `dlgbuild.py`, so Melkor's talk (`G0710001`) now properly resets `L071N04` to `0` at talk entry (matching GPL stack semantics). `tests/scenarios/money_computed.json` previously pre-set `L071N04 = 150` before `{"talk": "DS233"}`, which was wiped by the entry reset. Moved `SetGlobal('L071N04', 'GLOBAL', 150)` inside the dialog after entry resets (right before `"Okay! I'll sell you my jun-- er, vases."`). DS1 finish gate passed 15/15 including `money_computed`.
