---
type: task
title: 'DS1 baseline regression: walk_jog_toggle now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: baseline-regression-2026-12-10-1, ui-portrait-column, library-runner-creature-equipment, ds2-submap-table.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py]
tags: [testing, regression, baseline]
verify: [walk_jog_toggle]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-10T10:42:46Z
---

# DS1 baseline regression on main (2026-12-10)

**Opened (mainbuild, 2026-12-10):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

**Result (2026-12-10):** not a flake (reran: `Always Run 1 after one R`). Cause: ui-portrait-column's new
`PORTWIN` is the front window, so `WindowManager::GetFocusWindow` sent it the R key and GameControl's KeyMap never
saw it. Fixed in `DSPortraitColumn.Open` with `win.SetEventProxy(GUICommon.GameControl)` (as stock `Container.py`):
`walk_jog_toggle` passes again. `ui_portrait_column` fails on main too (double click never runs OnDoublePress), filed
as suite-fix [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md).

## Context
- Lost scenarios: `walk_jog_toggle`
- Merged since the previous baseline: baseline-regression-2026-12-10-1, ui-portrait-column, library-runner-creature-equipment, ds2-submap-table
- Previous baseline: 2026-12-10 05:26:59 at main bb5b66a2ad8f80774c2a7632481c603edb8224e1 (173/174 passed in 820s (-j4, 10 lib), reruns 37s)
- This baseline: 2026-12-10 05:42:46 at main 437189b13b43b8567c6e09b1d551b39566e5a7b3 (173/175 passed in 812s (-j4, 11 lib), reruns 30s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (baseline-regression-2026-12-10-1, ui-portrait-column, library-runner-creature-equipment, ds2-submap-table). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.
