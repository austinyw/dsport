---
type: reference
title: "Harness instance cap"
description: "Machine-wide limit on running GemRB instances (paths.GEMRB_SLOTS, DS_GEMRB_SLOTS): how it works, the cap check and the calibration that set the default."
status: draft
tags: [harness, testing, flaky, workflow]
resource: tools/buildlock.py
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T14:30:00Z
sources:
  - id: task
    resource: /tasks/harness-instance-cap.md
    title: "Task harness-instance-cap"
---

# Harness instance cap

Every scripted `harness.py` run takes one of `paths.GEMRB_SLOTS` slots before starting GemRB: OS locks on
`work/gemrb-slots/slot<k>.lock` in the main checkout (`buildlock.slot`), shared by every worktree; a dead
process frees its slot. Usage and the report note: [scenario format](/testing/scenario-format.md).
`DS_GEMRB_SLOTS` overrides the number. `tools/gemrb_peak.py [seconds] [interval] --match TEXT` samples the
process list and prints the peak `gemrb.exe` count (`--match` a worktree path to leave other sessions out).

## Cap check (2026-12-04)
Two `harness.py --all -j 8` at once (two build folders of one worktree), `DS_GEMRB_SLOTS=6`, sampled every
0.3 s: peak **6**, 913 of 1149 samples at exactly 6, never more. Both suites passed 131/131 (756 s and 790 s,
one rerun-pass). A single run with `DS_GEMRB_SLOTS=1` behind another reported `waited 28 s for a GemRB slot`.

## Calibration (2026-12-04)
Machine: Ryzen 9 9950X3D (16 cores / 32 threads), 62 GB RAM. Full DS1 suite (131 scenarios),
`DS_GEMRB_SLOTS=N harness.py --all -j N`, three runs per N, no other GemRB running (`build/calibrate.sh`).
"Rerun-passes" = scenarios that failed in parallel and passed on the serial rerun; no run had a final failure.

| N | wall time per run (s) | rerun-passes per run | which |
|---|---|---|---|
| 4 | 636, 582, 587 | 1, 0, 0 | party_member_vanishes |
| 8 | 322, 360, 337 | 0, 1, 1 | exit_side_effects, click_look |
| 12 | 278, 232, 272 | 1, 0, 1 | arena_opening x2 |
| 16 | 190, 253, 361 | 0, 2, 6 | map_window x2, yes_no_exit, arena_opening, fullscreen_toggle, pause_save_name, pause_save_quit, place_effect |

The best two again while `build_game.py ab` ran back to back into another build folder (9 builds of about
205 s each, none slowed by the runs):

| N | wall time per run (s) | rerun-passes per run | which |
|---|---|---|---|
| 8 | 363, 323, 327 | 1, 0, 0 | arena_opening |
| 12 | 282, 235, 339 | 1, 0, 2 | arena_opening x2, pickup_pile |

## Reading
- N = 4 to 12 flake at the same low rate (about one rerun-pass in two runs) and always in the same known
  scenarios (`UNTIL Global("GN003","GLOBAL",2)` in arena_opening / party_member_vanishes; `click: the target
  is off screen` in exit_side_effects / click_look): those are not load flakes, they fail at N = 4 too
  ([arena-stage2-until-flaky](/tasks/arena-stage2-until-flaky.md),
  [click-offscreen-flaky-j8](/tasks/click-offscreen-flaky-j8.md)). Since arena-stage2-until-flaky (2026-12-05)
  arena_opening's GN003 until has 45 s: its walk out of the pen takes 8.7-11.2 s, which left under 1 s of its old
  12 s budget, so a loaded game timed out there.
- N = 16 is where load shows: wall time stops falling (190-361 s) and rerun-passes jump to 2 and 6 in
  scenarios that never flake below it.
- The task's rule ("highest N with no rerun-pass in all runs") picks nothing, since the baseline flakes exist at
  every N; the default is the highest N that stays at that baseline both quiet and under a build: **8**
  (`paths.GEMRB_SLOTS`). 8 kept the baseline rate with a build running; 12 saves about 80 s per suite when quiet
  but under a build added a new flake (pickup_pile) and one run took 339 s. 8 is also half the cores, leaving
  room for builds and the workers' own Python.
- Builds do not take slots: at N = 8 a build in parallel changed nothing measurable (approach step 4 of the task
  not needed).
- With five workers each running `--all -j 4`, at most 8 GemRB run at once; a suite then takes longer (slots
  are shared) instead of flaking.
