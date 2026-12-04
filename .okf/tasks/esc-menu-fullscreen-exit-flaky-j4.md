---
type: task
title: 'esc_menu, exit_side_effects and fullscreen_toggle fail under --all -j4 (pass on rerun)'
description: 'Three scenarios failed together in one full -j4 run on 2026-12-03 and passed on the serial rerun.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:40:00Z
---

# esc_menu, exit_side_effects and fullscreen_toggle flaky under -j4

## Goal
The three scenarios pass in parallel `tools/harness.py --all` runs as they do alone.

## Context
- Seen in record-dialog-starts-parallel-flake (2026-12-03), the second of three `--all` runs (worktree runs `20261203-182056-esc_menu`, `-182147-exit_side_effects`, `-182153-fullscreen_toggle`, gone with the worktree); the other two runs passed all 127:
  - `esc_menu` step 2: `py: AssertionError: menu not open` (the Esc key's menu not yet open when the check ran).
  - `exit_side_effects` steps 1 and 7: `click: the target is off screen`, pos [1416, 408], view [776, 48]: the view had not moved to the point (see [click-scenarios-flaky-j4](/tasks/click-scenarios-flaky-j4.md), same class).
  - `fullscreen_toggle` steps 7 and 23: `dialog did not start`, then every dialog step fails.
- All three failed within a minute of each other: likely one load spike (another GemRB or a main rebuild running too).

**Result (2026-12-04, rechecked under the GemRB cap by [harness-instance-cap](/tasks/harness-instance-cap.md)):** 18 full DS1 runs at -j 4 to 16 with `DS_GEMRB_SLOTS` = -j ([table](/testing/harness-instance-cap.md)). The three -j4 runs had none of the three scenarios failing (done criterion met). Over all 18: esc_menu never failed; fullscreen_toggle failed once, only at -j16 (above the cap of 8, in a run with 6 load flakes); exit_side_effects failed once at -j8 with the same "click: the target is off screen" (view moved once and stopped short), not load: filed as [click-offscreen-flaky-j8](/tasks/click-offscreen-flaky-j8.md). The 2026-12-03 triple failure fits one load spike with no shared cap, which the cap now prevents.

## Approach
1. Reproduce with `--all` (or the three named, `-j4`); read each failure's timing in its events.jsonl.
2. Wait on the condition (menu open, view arrived, dialog started) rather than a fixed delay where a step still uses one.

## Done when
Three `--all` runs with no failure in these three scenarios.
