---
type: task
title: 'ds2_journal_end: "the temple added its quest" until times out'
description: 'On full DS2 builds ds2_journal_end now fails 27/28 at UNTIL Global("JQD2TMP1","GLOBAL",1) / "the temple added its quest", in main''s build (2026-12-05 04:24) and in worktrees, alongside the older trace-mismatch failure.'
status: draft
task_state: done
priority: 3
size: S
parent: arena-opening-celgor-swing-flaky
depends_on: []
touches: [tests/scenarios/ds2_journal_end.json, .okf/project/pitfalls.md]
tags: [harness, ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T05:00:00Z
---

# ds2_journal_end: "the temple added its quest" until times out

## Goal
ds2_journal_end passes all 28 expects on a full DS2 build, or the expect states why the temple quest no longer appears there.

Result (2026-12-06): "the temple added its quest" failed on the old 5 s wait, which main fixed with a 30 s wait (`9b19ea56`). The remaining failure, the scenario timing out during the D2RG44 load, comes from 27-60 MB temple creature scripts: [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md).

## Context
- Seen while running the DS2 suite for [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md) (2026-12-05): `UNTIL timeout: Global("JQD2TMP1","GLOBAL",1)`, `expect FAIL the temple added its quest`, in the run and its rerun. Main's own `build/harness/runs/20261205-042434-ds2_journal_end` and another worktree's 02:33 run fail the same way, so it is not that branch's change (it changes only arena_opening and lets `until` take a list).
- Earlier runs failed 28/28 on the trace mismatch tracked in [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md); check whether both have one cause.

## Approach
Read a failing run's report and run.log: does the temple dialog open, and which state sets JQD2TMP1? Compare with the last 28/28 run's dialog path.

## Done when
ds2_journal_end passes 3 full-DS2 runs in a row, or the failure is pinned to a cause with a task of its own.

## Findings (2026-12-06)
- Cause: the old 5 s `until Global("JQD2TMP1","GLOBAL",1)` wait. It was raised to 30 s in `2ffa6520` (task [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md)), merged into main at `9b19ea56` (2026-12-05 22:20). This task was filed before that merge, so its failing runs all used the 5 s wait.
- Evidence: main's archived runs (`build/harness/runs/*-ds2_journal_end`). The wait's timeout is read from each run's `scenario.json`, and the TMP1 time is the gap between the "party is in the Temple" and "DS_AREA" expects in `events.jsonl`:
  - 9 runs with the 5 s wait (2026-12-05 10:18-17:23): 5 failed 27/28 at this wait, with 6.6-7.1 s gaps. The other 4 showed 28/28 but failed on the trace mismatch; two of those had 2.1 s gaps.
  - 3 runs with the 30 s wait (22:49, 23:07, 01:40): PASS 28/28, gaps 7.2-7.3 s.
  - In every run the entry appears; it is never missing. The temple init (`D2RG44.baf`, DS_AREA = 1068 at the end of a block that starts with `FadeToColor([1.0])` and ends with `FadeFromColor([20.0])`) and BALDUR's `DS_AREA`/`JQD2TMP1` block are unchanged. The two groups (about 2 s and about 7 s) look like timing within the area entry, not machine load. Not a defect: the entry appears either way.
  - The trace-mismatch failure had a different cause (the wrong statue dialog name), fixed by the same branch.
- Done-when check 1 (game at main d156dcb5, `build_ds2.py b`, scenario unchanged): run 1 PASS 28/28 in 321 s, run 2 PASS 28/28 in 291 s, run 3 FAIL 8/8 in 402 s ("no done event": the 360 s scenario timeout hit while it was still waiting for D2RG44). So the TMP1 wait was fixed, but the trip there was not.
- Second cause, the trip: the time from the `do LeaveAreaLUA("D2RG44",...)` to the `until AreaCheck("D2RG44")` was 105-117 s in main's runs at 11:13-17:23, 154 s at 22:49-01:40, and 229 s and over 340 s in this worktree. The `until` (150 s) never times out, because `DSHarness._Tick` returns early while `GetAreaInfo()` raises (between areas). Only the scenario's 360 s timeout ends the run.
- Why the trip is slow: loading D2RG44's actors. 14 DS2 BCS files are over 5 MB (DS438 60 MB, DS467 48, DS426 27, ...; 438 MB in all), mostly clone `ChangeSpecifics`/`ChangeEnemyAlly` lines repeated thousands of times, and GemRB parses BCS byte by byte. During the stall, `run.log` stops at `Loading actors` / `DS426.bcs` while GemRB uses about 0.8 of a core.
- Tried and reverted: sending Player2-4 to D2RG44 before Player1 (as ds2_intr_first_visit does). The move now started at once (`MoveBetweenAreas: Terrannus`), but the run still hung in the actor load and timed out at 402 s. The scenario stays as on main; no timeout was loosened.
- Outcome: the temple-quest failure was the 5 s wait, already fixed on main. The remaining failure is pinned to the script size, with its own task: [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md). The runs above were made with 13 GemRB processes from other workers on the machine, which makes the stall longer.
