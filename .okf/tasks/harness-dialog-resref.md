---
type: task
title: 'Harness: check the open dialog''s resref in talk/dialog steps'
description: 'A "dialog" step accepts whatever dialog is open and labels it with the expected name, so a wrong dialog can pass unnoticed.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tools/plain/dsrc.py, tools/plain/dlgtrace.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T11:20:00Z
---

# Harness: check the open dialog's resref

## Goal
Result (2026-11-26): done. No Python API names the open dialog, so the check is indirect: a talk/dialog step waits for a dialog it still follows to close, a trace mismatch now fails the scenario, and the DT value is +1 (s0 t0 used to equal "unset", which let a wrong dialog pass). Checked with `hostile_turn` naming S067E77F: FAIL (trace var mismatch). It also caught a real wrong dialog in `yes_no_exit` (S0602B55 opened, not S0601469): new task [Box conditions on LastTrigger](/tasks/trigger-box-condition.md). Details in [Scenario format](/testing/scenario-format.md).

`talk`/`dialog` steps should fail when the dialog GemRB actually opened is not the expected one.

## Context
- Found while verifying [USEWITH replies](/tasks/usewith-dialogue-replies.md): after a failed `say`, the still-open G00503A3 was reported as `S005DEDC` by the next `{"dialog": "S005DEDC"}` step (DSHarness.py: the wait ends on `InDialog()` and then reads states of `cur["dlg"]`), so the transcript showed S005DEDC text that never ran.
- [Play-test harness](/testing/play-test-harness.md), [Scenario format](/testing/scenario-format.md).

## Approach
Find the open dialog's resref from Python (e.g. the speaker's dialog via a GemRB API, or a trace variable the dialog build sets in each root) and emit a fail on a mismatch; a `dialog` step may also need to wait until the previous dialog has closed.

## Done when
A scenario whose `dialog` step names the wrong dialog fails; all scenarios pass.

## Depends on
- Nothing.
