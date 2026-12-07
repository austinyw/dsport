---
type: task
title: 'DS1 baseline regression: dialog_trace_stale, esc_menu, fullscreen_toggle, item_identify now fail on main'
description: 'main''s DS1 baseline lost 4 scenario(s) that passed before; merged since: ship-merged-upstream-fixes-1206, harness-aim-real-cursor.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [dialog_trace_stale, esc_menu, fullscreen_toggle, item_identify]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-07T05:36:59Z
---

# DS1 baseline regression on main (2026-12-07)

**Opened (mainbuild, 2026-12-07):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `dialog_trace_stale`, `esc_menu`, `fullscreen_toggle`, `item_identify`
- Merged since the previous baseline: ship-merged-upstream-fixes-1206, harness-aim-real-cursor
- Previous baseline: 2026-12-06 22:55:41 at main b4c4e0c8f4da043c13b6b7107e42a2abe13abb18 (154/154 passed in 760s (-j4))
- This baseline: 2026-12-07 00:36:59 at main db508b1bff75378075d57656474902a6446cfb4b (incomplete (killed?): exit 1, 131 scenarios reported, no summary line)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result (2026-12-07)
Not a code regression: the `2026-12-07 00:36:59` baseline on `db508b1b` was killed mid-run (`incomplete (killed?): exit 1, 131 scenarios reported, no summary line`). Main's completed baseline at `2026-12-07 03:57:33` (build `45e16c28`) passed **159/159** (`failed: []`), with `dialog_trace_stale`, `esc_menu`, `fullscreen_toggle`, and `item_identify` all passing on the first run (none flaky). No code change needed.
