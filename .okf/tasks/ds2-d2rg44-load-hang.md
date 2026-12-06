---
type: task
title: 'ds2_death_give and ds2_journal_end hang loading D2RG44 in worktree suite runs'
description: 'Since about 02:30 on 2026-12-06, GemRB hangs after LeaveAreaLUA("D2RG44") at "Loading actors" in three worktrees, and main''s own built game does the same under --prove. Main''s baseline (01:40) passed 20/20. Find out why and fix it.'
status: draft
task_state: open
priority: 1
size: S
parent: dialog-continue-button-art
depends_on: []
touches: [tests/scenarios/ds2_death_give.json, tests/scenarios/ds2_journal_end.json]
tags: [testing, ds2, suite-fix]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:20:00Z
---

# ds2_death_give and ds2_journal_end hang loading D2RG44

## Goal
`harness.py --all --ds2` must pass in worktrees again. Since about 02:30 on 2026-12-06, `ds2_death_give` and `ds2_journal_end` fail in every worktree that runs the DS2 suite (first run and rerun). Main's last DS2 baseline (2026-12-06 01:40, head d36d929, game db91944) passed 20/20.

## Evidence (dialog-continue-button-art, 2026-12-06)
- Report: `ds2_death_give: FAIL expects 0/0, 282s, end: no done event (crash? exit code 1)`. The last event is `do LeaveAreaLUA("D2RG44","",[4008.1320],0)` at t=16-22 s. The last line of `run.log` is `[AREImporter/DEBUG]: Loading actors` for D2RG44, after `Decompressing D2RG44.cbf` and after `PlaySound(intr49)`. So GemRB hangs until the harness timeout; it does not crash right away. `ds2_journal_end` stops at the same point.
- `harness.py --prove ds2_death_give --ds2` gives `main's game FAIL` with the same report. Main's built DS2 game, copied into the worktree's `build/prove-base/`, hangs too. So the branch's change does not cause it.
- The worktree's `build/ds2` (override, data, everything else) and `gui-ds2` are byte-identical to main's `build/` copies, apart from the branch's `dsdlgbtn.bam` and `DSDialogUI.py`. Putting main's `DSDialogUI.py` back still fails.
- Other worktrees in the same window: `upstream-dualclass-lookup-guards` (02:53) failed `ds2_allegiance, ds2_death_give, ds2_journal_end`; `spell-area-line-centred` (03:05) failed `ds2_death_give, ds2_journal_end`.
- `ds2_ward_door` timed out once at the end and passed on rerun. About 9 `gemrb.exe` were running machine-wide, and the harness waited up to 110 s for a GemRB slot.

## Leads (untested)
- Machine load or contention (many workers' GemRB at once). Run the two scenarios alone on a quiet machine, in main and in a worktree.
- The worktree path is longer than main's `build/` path (a fixed-size path buffer in the actor/animation loading?).
- `gemrb-build/ship-install/plugins/SDLVideo.dll` changed at 2026-12-05 22:50, before the passing baseline, so it is probably not the cause.

## Done when
Both scenarios pass in a worktree's `harness.py --all --ds2`, and the cause is written down here.
