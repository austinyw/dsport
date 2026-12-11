---
type: task
title: 'Harness start check skips silently when its probe times out'
description: 'DSHarness.Setup reads Player1 by a queued SaveObjectLocation; when a dialog or anything else holds it past 3 s, start.pos is not checked and nothing is reported, which hid a bad search_flag start point.'
status: draft
task_state: done
verify_none: no code or scenario change; the fix landed in harness-start-pos-null-probe (feb1315c), this task only re-checked both suites for unchecked start positions
priority: 5
size: S
depends_on: []
parent: search-flag-start-flaky
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T16:40:00Z
---

# Harness start check skips silently when its probe times out

## Goal
A scenario whose start position was never checked says so, and no suite scenario hides a bad `start.pos`.

## Context
- [search-flag-start-flaky](/tasks/search-flag-start-flaky.md): `Setup` in `gemrb/GUIScripts/darksun/DSHarness.py` queues `SaveObjectLocation("GLOBALDSHPOS",...)` on Player1 and waits 3 s (`probe_until`). If `DSHPOS` is still 0, `at` is None and the `START_POS_SLACK` check is skipped without a note. In search_flag an in-sight greeting opened a dialog in that window, the dialog held the probe, and an unfree start point passed for days.
- Any scenario whose start area arms a greeting that can fire right after the jump may hide the same problem.

## Approach
Emit a NOTE (or fail) when the probe times out with `start.pos` set, run `harness.py --all` and fix each scenario that reports it (move its start point, or hold its greeting from `pre_globals` as [Scenario format](/testing/scenario-format.md) describes).

## Done when
(Narrowed by the user, 2026-12-10.) No run reports an unchecked start position. The passing-suite part belongs to the scenarios' own fix tasks ([ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md), [suite-fix-dummy-input-keys](/tasks/suite-fix-dummy-input-keys.md)).
Met: 0 `was not checked` in 394 run reports (Result below). Marked done by the user's answer, 2026-12-10.

## Result (2026-12-10)
Already fixed by [harness-start-pos-null-probe](/tasks/harness-start-pos-null-probe.md) (feb1315c, on main): when the probe times out with `start.pos` set, `Setup` keeps it queued (`S["pos_late"]`), `CheckStartPos` checks it once it answers (`start pos=.. at=..`, fail beyond `START_POS_SLACK`), and at the end it emits `WARN start.pos [..] was not checked` if it never answered (`DSHarness.py` `CheckStartPos`/`Setup`). The skip is no longer silent, so this branch changes no code.
Re-check on main's tree (b0cd4d2b) in this worktree: DS1 `harness.py --all` 173/175 and DS2 `--all --ds2` 33/34. No report under `build/harness/runs` contains `was not checked`, so every start position was checked. The 3 failures are unrelated to the start probe and fail every time with input sent inside GemRB under dummy video (`walk_jog_toggle` R key, `ui_portrait_column` double click, `ds2_exit_d2rg01` exit click). They are filed as suite-fix task [suite-fix-dummy-input-keys](/tasks/suite-fix-dummy-input-keys.md).

## Open question for the user (2026-12-10, after verifier fail 1)
Narrow "Done when" to "no run reports an unchecked start position"? That part is met (0 `was not checked` in 394 run reports). The "`harness.py --all` passes" part is blocked only by failures unrelated to the start probe, each now owned by its own open suite-fix task:
- `walk_jog_toggle`: already fixed on main by baseline-regression-2026-12-10-2 (67345bce).
- `ui_portrait_column`: [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md) (open, suite-fix).
- `ds2_exit_d2rg01`: [suite-fix-dummy-input-keys](/tasks/suite-fix-dummy-input-keys.md), now narrowed to this one scenario; main's own runs at 07:09/07:26/07:29 still fail with `UNTIL timeout: AreaCheckObject("D2RG32",Player1)`.

Tried: merged main (43e81059) into this branch; did not fix the two scenarios here because each is another task's scope and this task's code change already landed. If the user agrees, set `task_state: done`; otherwise add `depends_on: [ui-portrait-column-double-click, suite-fix-dummy-input-keys]` and re-run both `--all` suites after they merge.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task's "Done when" requires `harness.py --all` to pass, but my own runs on this branch exit 1 in both games (DS1 173/175 with `walk_jog_toggle` and `ui_portrait_column` failing, DS2 33/34 with `ds2_exit_d2rg01` failing), and the author moved those failures into suite-fix-dummy-input-keys instead of meeting the condition. Either make the three scenarios pass so both `--all` runs exit 0, or have the user agree to narrow this task's "Done when" to "no run reports an unchecked start position" and say in the task file that suite-fix-dummy-input-keys now covers the passing-suite condition; the unchecked-start part is already met (0 "was not checked" in 394 run reports).

- check-done-when: fail - My own runs of `harness.py --all` (exit 1, 173/175) and `--all --ds2` (exit 1, 33/34) do not pass, though 0 runs reported "was not checked".
- check-scenarios: n/a - The branch adds and changes no scenarios (`git diff main...HEAD -- tests/` is empty).
- check-loosened: n/a - No file under tests/ changed on this branch, so no expect, wait or timeout was loosened.
- check-todo-delta: n/a - This is a harness task with no translator or script-patch change, only two .okf task files.
- check-followups: fail - The filed task suite-fix-dummy-input-keys exists to make the three failing scenarios pass, which is this task's own "`harness.py --all` passes" condition moved to another task rather than new scope.
