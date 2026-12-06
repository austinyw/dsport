---
type: task
title: 'Harness: a repeated dialog step passes its trace check on the previous run''s DT value'
description: 'CheckEffects only compares DT<dlg> with the expected value, so a second "dialog" step naming a dialog that already ran the same transition is "traced" even when the engine opened another dialog.'
status: draft
task_state: done
priority: 3
size: S
parent: ds2-journal-end-trace-mismatch
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tools/plain/dlgtrace.py, tests/scenarios/dialog_trace_stale.json]
verify: [dialog_trace_stale, click_look]
tags: [harness, testing, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T04:30:00-05:00
---

# Harness: stale DT values pass the trace check

**Opened (agent, 2026-12-05):** from [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md).

## Context
- `ds2_journal_end` named `S124BBDC` for relics 2 and 3, but the engine opened `S124BBDE` and `S124BBE0` (each statue has its own copy). Both choices were reported traced: `DTS124BBDC` was still 1 from relic 1, and `DSHarness.CheckEffects` only tests `GetGameVar("DT" + dlg) == want`.
- [Harness: check the open dialog's resref](/tasks/harness-dialog-resref.md) relies on the trace mismatch to catch a wrong dialog; that fails for a dialog (and transition) that already ran earlier in the scenario.

## Approach
When a `talk`/`dialog` step sees its dialog open (or in `Choose`), set `DT<dlg>` to 0 before the choice, so only a fresh write matches; or record the value at choose time and require a change. Check that the pinned-random and merged-effects paths still work, and add a scenario that names the wrong copy of a repeated dialog and must fail.

## Done when
A scenario whose second `dialog` step names a dialog that did not open fails with a trace mismatch, and the DS1 and DS2 suites still pass.

## Outcome (agent, 2026-12-06)
- `DSHarness.Choose` runs `CheckEffects()` and then sets `DT<dlg>` (the dialog the harness believes is open) to 0 before `DialogChoose`. A queued transition whose write already landed is matched by the flush; one still queued runs with this choice and writes after the reset. So the pinned-random and merged-effects paths keep working (the suites below).
- `harness.py play_log` and `tools/plain/dlgtrace.py` skip the 0 writes in `DebugMode=4` logs.
- New scenario key `"expect_trace_mismatch": true` (harness.py `report`): the scenario passes only when the trace check fails. New scenario `dialog_trace_stale` (DS1, D1RG03): sets `DTS067E778 = 1` as if that dialog had run, clicks statue 2014 (opens `S067E77F`) and names `S067E778`. With the fix: PASS (trace var mismatch). With the reset line replaced by `pass`: FAIL, the choice reported traced (runs `build/harness/runs/20261206-050338-*` and `-050403-*`, local only).
- `--prove` cannot show this (it syncs the branch's DSHarness into the run on main's game), so the scenario says `covers_existing` with the by-hand proof; follow-up [harness-prove-driver-changes](/tasks/harness-prove-driver-changes.md).
- Docs: [Dialog path tracing](/testing/dialog-path-tracing.md) ("Stale trace values"), [Scenario format](/testing/scenario-format.md) (`expect_trace_mismatch`).
- Suites (2026-12-06): DS1 137/137 (talker_look flaky, passed on rerun; it is in `work/flaky.log` twice before). DS2 18/20: `ds2_death_give` and `ds2_journal_end` time out travelling to D2RG44 before any dialog step, as in main's baseline of 03:26 (open task [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)), so `ds2_journal_end` is not a `verify:` name here.
- After merging main (cd27bcc6) and rebuilding both games (2026-12-06): DS1 138/138 in 669 s, DS2 21/21 in 379 s with no reruns (`ds2_death_give` 242 s and `ds2_journal_end` 285 s now pass too).
