---
type: task
title: 'ds2_death_give and ds2_journal_end hang loading D2RG44 in worktree suite runs'
description: 'Since about 02:30 on 2026-12-06, GemRB hangs after LeaveAreaLUA("D2RG44") at "Loading actors" in three worktrees, and main''s own built game does the same under --prove. Main''s baseline (01:40) passed 20/20. Find out why and fix it.'
status: draft
task_state: in-progress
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

## Cause (2026-12-06)
Not a hang and not a path or branch issue. GemRB is still parsing the D2RG44 creature scripts at `Loading actors`. Those scripts are 27-60 MB each (DS438 60.8 MB, DS467 48.1, DS434 44.9, DS523 39.9, DS433 38.6, DS406 27.4 in main's `build/ds2/override`), and GemRB 0.9.5 parses BCS byte by byte (gemrb-facts, `CacheScript`). The trip takes about 105-157 s on a quiet machine. On 2026-12-06, 13-14 `gemrb.exe` from parallel workers were running (14 at the start of this task), and each loaded trip took 229 s to over 370 s. That is past `ds2_death_give`'s 240 s (+40) limit and `ds2_journal_end`'s 360 s (+40) limit, so the harness reported "no done event". Main's 01:40 baseline passed on the same scripts because fewer workers were running then. The scripts are large because the per-unit branch-budget expansion repeats each clone's allegiance flip (`ChangeEnemyAlly`/`ChangeSpecifics("DSnnn_k")` for up to 10 clones) in every unit. See `work/ds2/merged/baf/DS438.baf` around line 1140.

## Fix
- Interim (this task): the scenario timeouts are now 600 s (`ds2_death_give`) and 720 s (`ds2_journal_end`), so a trip slowed down by a loaded machine still fits. On a quiet machine the scenarios end as soon as they are done, so the higher limit costs nothing there.
- Real fix: shrink the scripts. That is [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) (proposed). Promote it to make the temple entry quick for players too. Once it lands, lower these timeouts again.
