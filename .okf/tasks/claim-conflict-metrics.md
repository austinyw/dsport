---
type: task
title: 'Report claim waits, merge conflicts and re-gate cost per day'
description: 'A small report from summary.log, the claims file history and worker logs: how long ready tasks waited on overlapping claims, how many finishes hit a conflict, and what resolving and re-gating cost (minutes, $). Gives claims-allow-overlap its before/after numbers.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/conflict_report.py, tools/session.py, .okf/project/task-workflow.md]
tags: [workflow, automation]
verify_none: Report tool; proof is its --selftest and one real run's numbers in the Result.
---

# Report claim waits, merge conflicts and re-gate cost per day

**Opened (user, 2026-12-18)** with [claims-allow-overlap](/tasks/claims-allow-overlap.md): the trade between waiting for a file and resolving a conflict should be measured, not guessed.

## Do
1. Make sure the data exists: `session.py` logs each claim refusal for overlap (slug, holder, paths, time) and each overlapping claim once claims-allow-overlap lands (`SHARED`); `finish` already logs `REFUSED conflict <file>` to `summary.log`. Add only what is missing (e.g. refusal lines, which `summary.log` has none of today: `touches files held by` appears 0 times, since workers skip a blocked task silently).
2. `tools/conflict_report.py [--days N]`: per day, ready-task minutes blocked by an overlapping claim (by task and holder), finishes refused for a conflict (by file), and for those tasks the minutes and $ from the refusal to the final finish (summary.log `DONE` / `SPEND` lines). Keep the output short.
3. Confirm the first real overlapping pair since [claims-allow-overlap](/tasks/claims-allow-overlap.md) (likely stage-b-no-pool-slot with ds1-intro-playback on `tools/build_game.py`): both claimed together (`SHARED` in the start output), both merged after one gate each (`GATE ... main merged into the branch` in the later one's gate log). If not, file what broke.
4. Run it for the days available now (the baseline) and put the table in the Result; link it from task-workflow's Claims section.

## Done when
`conflict_report.py --selftest` passes, and the Result has the baseline table (conflicts and their cost are in the logs now; blocked minutes from the day the logging lands).

## Result
Done 2026-12-18. `session.py` now logs claim overlap events to `<main>/work/worker-logs/claims.log` (`log_claim_event`): `BLOCKED <slug> <holder> <paths>` for every ready task a `start` refuses for a holder's files (the picker and `--task`, dry runs included, since workers poll with them; one line per pair at most every 5 min), `SHARED` for each claim made sharing files, and `GATE-MERGED` / `GATE-CONFLICT` when the gate merges a moved main. `tools/conflict_report.py [--days N] [--logs DIR]` prints per day blocked minutes, shared claims, gate merges and conflicts, finishes refused for a merge conflict, and for each task first refused that day the wall minutes, session and gate minutes and $ (session lines of summary.log; `SPEND` lines would count twice) from the refusal to its final merge (`VERIFIED ... merged` / `MERGED`); then the files refused for, the longest waits and the costliest chains. Linked from task-workflow's Claims bullet.

Checks: `conflict_report.py --selftest` 7/7 ok; `session.py --selftest` exit 0 with the new `claims.log: BLOCKED throttled, SHARED and GATE lines written` check (its other checks write to a temp claims.log). Under `CLAUDE_HEADLESS_WORKER=1` four `overlap:` checks fail on main's unchanged `session.py` too: filed [session-selftest-worker-env](/tasks/session-selftest-worker-env.md).

Baseline (`conflict_report.py`, 2026-12-18 04:40; claims.log did not exist yet, so blocked/shared/gate columns start now):
```
day         blocked shared gmerge gconfl refused   wait   sess       $
2026-12-10        -      -      -      -      11   3060    461   15.30  (4 open)
2026-12-11        -      -      -      -       5   2295    881   18.24  (1 open)
2026-12-12        -      -      -      -       2    727    389    7.23
2026-12-13        -      -      -      -       1      -      -       -  (1 open)
2026-12-17        -      -      -      -       7   2546    768   10.37  (2 open)
total             -      -      -      -      26   8628   2499   51.14  (8 open)

refused for: .okf/tasks/index.md 11, .okf/ideas/ui-mix.md 7, .okf/project/pitfalls.md 7, tools/items.py 3, .okf/gameplay/character-rules.md 2, .okf/engine/gemrb-facts.md 2, .okf/translation/translator-internals.md 2, gemrb/override/action.ids 1
costliest: ui-journal-window $8.33 1405 min, ds2-bcs-shared-tail-units $8.21 943 min, ds2-haste-any-side $6.02 470 min, ds2-clone-after-missing-getxy $3.69 444 min, ds2-level2-4-priest-spell-effects $3.07 564 min
```
So far 26 finishes were refused for a merge conflict (23 tasks-to-merge chains), costing $51 and 2499 session minutes until the merge; `.okf/tasks/index.md` is in 11 of them (the gate now takes main's board on its own). Wall minutes include idle time and verifier retries, so read them as an upper bound. `open` = no `VERIFIED/MERGED ... merged` for the task in summary.log after the refusal (later merged by hand, dropped, or still held); its cost is counted up to its last session.

Step 3: no real overlapping pair yet. Since claims-allow-overlap merged (01:43) every claim was a `RESUME` or shared nothing (`CLAIMED build-worker-memory-profile` 03:28, this task 04:22); stage-b-no-pool-slot is still open while ds1-intro-playback holds `tools/build_game.py`. Filed [claim-overlap-first-pair-check](/tasks/claim-overlap-first-pair-check.md) to confirm it from claims.log once it happens. Players notice nothing: this is worker tooling only.