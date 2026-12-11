---
type: task
title: 'DS1 baseline regression: options_display, ui_spellbook_windows now fail on main'
description: 'main''s DS1 baseline lost 2 scenario(s) that passed before; merged since: ui-hotkeys, ds1-default-party-uncaptured-books, ds-dim-spoken-choices-enable, ds1-hold-undead-only, music-gm-posix, area3d-kit.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/options_display.json]
tags: [testing, regression, baseline]
verify: [options_display, ui_spellbook_windows]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-11T08:04:44Z
---

# DS1 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `options_display`, `ui_spellbook_windows`
- Merged since the previous baseline: ui-hotkeys, ds1-default-party-uncaptured-books, ds-dim-spoken-choices-enable, ds1-hold-undead-only, music-gm-posix, area3d-kit
- Previous baseline: 2026-12-11 02:29:34 at main 68761bbf3d55389d1b5d3aa7aa3a9e1eb3a880ac (196/199 passed in 1053s (-j4, 11 lib), reruns 57s)
- This baseline: 2026-12-11 03:04:44 at main e3bc88c944b906c039f2e6218944def669fac18f (196/201 passed in 1143s (-j4, 11 lib), reruns 104s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ui-hotkeys, ds1-default-party-uncaptured-books, ds-dim-spoken-choices-enable, ds1-hold-undead-only, music-gm-posix, area3d-kit). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result (2026-12-11)
- **options_display**: not a bug in the game. ui-hotkeys (merge cff8a988) added a "Keys: LIST" row as
  `DSOptionsPanel.KEYS_ROW` (row 5), and step 14 still asserted every row from 3 to `ROWS` was hidden
  ("planned rows shown"). The step now checks that rows 3-4 are hidden and that row 5 is visible and reads
  `('Keys', 'LIST')`. Before the fix it failed in both baseline runs; after the fix, `harness.py options_display`
  passes in this worktree (0/0, 21s).
- **ui_spellbook_windows**: main had already fixed it by the time this task was claimed.
  pc-spell-slots-chargen-levelup (344c8cbf, merged after the baseline commit e3bc88c9) rewrote step 19:
  it now selects Cilla (PC 4) before pressing the Priest button, and the template's stray priest slot is gone.
  At e3bc88c9 the press found the button disabled in both runs. On this branch (current main plus the fix above),
  `harness.py ui_spellbook_windows` passes (5/5, 27s). No change was made for it.
