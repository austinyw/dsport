---
type: task
title: 'DS2 scenarios time out under machine load: D2RG44 load stall (ds2_death_give, ds2_journal_end) and slow starts (ds2_allegiance)'
description: 'Since about 02:30 on 2026-12-06, with 8-16 GemRB instances running, ds2_death_give and ds2_journal_end stall entering D2RG44 past their timeouts and ds2_allegiance reaches ready at 53 s of its 60 s; main fails the same way. Find out where the time goes and make the DS2 suite pass at the machine''s slot cap. Merged with harness-ds2-load-timeout and ds2-d2rg44-load-timeout (2026-12-06).'
status: draft
task_state: done
priority: 1
size: M
parent: dialog-continue-button-art
depends_on: []
touches: [tests/scenarios/ds2_death_give.json, tests/scenarios/ds2_journal_end.json, tests/scenarios/ds2_allegiance.json, tools/harness.py, tools/paths.py]
tags: [testing, ds2, suite-fix, harness, flaky]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:20:00Z
---

# ds2_death_give and ds2_journal_end hang loading D2RG44

## Goal
`harness.py --all --ds2` must pass in worktrees again. Since about 02:30 on 2026-12-06, `ds2_death_give` and `ds2_journal_end` fail in every worktree that runs the DS2 suite (first run and rerun). Main's last DS2 baseline (2026-12-06 01:40, head d36d929, game db91944) passed 20/20.

**Result (2026-12-07):** fixed by the two script-loading fixes, no harness change needed for the timing: at the full 16-slot cap (DS2 suite `-j 16 --retry 0`, peak 16 `gemrb.exe`), 3 of 3 runs passed all three scenarios with no reruns (`ds2_death_give` 24-25 s of 240, `ds2_allegiance` 20-25 s of 60, `ds2_journal_end` 85-86 s of 360; on 2026-12-06 they took 282+, 53+ and 400+ s). The branch's interim 600/720 s timeouts were reverted to main's 240/360. A harness kill at the time limit is now reported as `timeout (... killed by the harness ...)`, not `crash?`.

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

## Merged in (user, 2026-12-06)
Three workers filed this one cause separately; this task now holds all of it.
- From [harness-ds2-load-timeout](/tasks/harness-ds2-load-timeout.md) (rejected as a duplicate; filed by [baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md), see its "Findings"): no game change between main's passing 01:40 and failing 03:26 DS2 baselines; every failure is a timeout. `ds2_allegiance` reaches `ready` at 52.9 s under load (16.4 s quiet) against `"timeout": 60`, counted from the scenario start, so loading uses most of it. The machine-wide cap `paths.GEMRB_SLOTS = 16` was calibrated on the DS1 suite only (`.okf/testing/harness-instance-cap.md`); DS2 area loads are much heavier.
- From `ds2-d2rg44-load-timeout` (filed on the drmtxt2-override-remove branch; rejected as a duplicate 2026-12-07): unloaded, `ds2_death_give` passes in 183 s against its 240 s timeout, most of it entering D2RG44 (its large BCS files are parsed byte by byte, see the reference's "BCS loading is byte-wise"). Under load the last log line is `Found 'DS429.bcs'`, then 282 s and `no done event (crash? exit code 1)`; `ds2_journal_end` passes 8/8 expects, then 402 s against 360 s. The same stall happens with the empty `drmtxt2.2da` put back.
- From [baseline-regression-2026-12-06-2](/tasks/baseline-regression-2026-12-06-2.md) (the second time main's DS2 baseline lost these three, 2026-12-06): alone in a worktree at main 2286109d (5-15 other GemRB instances), all three pass: `ds2_allegiance` 10/10 in 32 s, `ds2_death_give` 6/6 in 210 s, `ds2_journal_end` 28/28 in 292 s. `--all --ds2` -j4 in the same worktree right after: 19/21, `ds2_allegiance` timeout at 62/63 s (rerun reached `ready` and 5 expects), `ds2_journal_end` 402 s then 363 s on rerun; `ds2_death_give` 282 s, passed 240 s on rerun. Every baseline will keep filing this until this task lands.
- From [baseline-regression-2026-12-06-3](/tasks/baseline-regression-2026-12-06-3.md) (third time, 2026-12-06 15:33, main 2ea54733; no game change since the passing c80f141d): alone in a worktree at main ec11d1d9, with 11-13 other GemRB instances running, both fail: `ds2_death_give` 0/0 at 282 s (`crash? exit code 1`), `ds2_journal_end` 8/8 then timeout at 393 s. So under heavy load, running alone no longer passes either.

## Approach (pick after measuring)
1. Run the three alone on a quiet machine, in main and in a worktree, to confirm load is the whole cause (the baseline task waits on the same run).
2. Measure where the time goes entering D2RG44 (timestamps in run.log, or the harness's event times), and the DS2 suite at 4, 8, 12, 16 machine-wide instances as in the DS1 calibration; record it in `.okf/testing/harness-instance-cap.md`.
3. Fix, one or more of: (a) start the scenario timeout at `ready`, with a separate generous load limit, so loading under load does not count against the steps (also helps slow DS1 starts); (b) count a DS2 instance as more than one slot; (c) raise these scenarios' timeouts or start them nearer D2RG44.
4. If a scenario timeout is reported as `crash? exit code 1`, make it say `timeout` (`ds2_ward_door` reports `end: timeout`).

## Done when
With the machine at its slot cap, `harness.py --all --ds2` passes all three without reruns (back it with before/after numbers), a scenario timeout is reported as a timeout, and the cause is written down here.

## Buffered BCS read now on ship (Claude, 2026-12-07)
`ship-install` now has #2588 (loose BCS read through a mapped file, `e7bfb4b8b`) and the fade fix. Same three scenarios, quiet machine, -j2, before -> after: `ds2_death_give` 49 -> 19 s, `ds2_journal_end` 107 -> 80 s, `ds2_allegiance` 27 -> 21 s; DS2 suite 28/28 in 178 s at -j4. Under load not measured yet: rerun the slot-cap measurement of "Approach" 2 on this build before changing timeouts or slot weights.


## Cause and measurement (Claude, 2026-12-07, resumed branch)
**Cause.** Not a hang: GemRB was still parsing D2RG44's creature scripts while `Loading actors`. Before
[ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) the 12 temple BCS held 420-438 MB
(DS438 60.8 MB), because the per-unit branch-budget unrolling repeated each clone's allegiance flip in thousands of
units; GemRB 0.9.5 read a loose BCS byte by byte. Quiet, that took 105-157 s; with 13-15 parallel GemRB it fell to
about 0.3 MB/s (2026-12-06, 15 `gemrb.exe`: 8 scripts, ~175 MB in 600 s), so no sensible timeout fit. The byte-wise
read made it contention-bound rather than CPU-bound (the DS1 cap calibration saw 7-14% CPU at 16 instances).
`ds2_allegiance`'s slow `ready` (53 s) was the same load on DS2's start area.
**Fix.** Two changes, neither in the harness: the scripts shrank to 57 MB (script-size task), and `ship-install`
reads a loose BCS through a mapped file (GemRB #2588, cherry-picked 2026-12-07).
**Measured** on this branch's build (main 0f1e49db merged; ship with #2588), `--retry 0`, no other GemRB running:

| run | GemRB peak | ds2_death_give | ds2_allegiance | ds2_journal_end | suite |
|---|---|---|---|---|---|
| quiet, the three at -j3 | 3 | 20 s | 22 s | 82 s | 3/3 in 82 s |
| DS2 suite -j16, run 1 | 16 | 24 s | 25 s | 85 s | 28/28 in 101 s |
| DS2 suite -j16, run 2 | 16 | 25 s | 20 s | 86 s | 28/28 in 96 s |
| DS2 suite -j16, run 3 | 16 | 25 s | 25 s | 86 s | 27/28 in 96 s |

Run 3's one failure is `ds2_faction_staged` (2/9 expects, ended "steps done": the attack handler did not create
DS224 in time), an unrelated intermittent flake seen before (ds2-dscombat notes); filed as
[ds2-faction-staged-flaky](/tasks/ds2-faction-staged-flaky.md).
**Not done, not needed:** a DS2 slot weight, a timeout that starts at `ready`, raised timeouts (the branch's
600/720 s went back to 240/360). **Done:** `harness._run` records a `harness_kill` event when GemRB is still
running at the limit (scenario timeout + 40 s), and the report ends `timeout (no done event; killed by the harness
at N s, the scenario timeout + 40)` instead of `no done event (crash? exit code 1)`.