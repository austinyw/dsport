---
type: task
title: 'Harness: a repeated dialog step passes its trace check on the previous run''s DT value'
description: 'CheckEffects only compares DT<dlg> with the expected value, so a second "dialog" step naming a dialog that already ran the same transition is "traced" even when the engine opened another dialog.'
status: draft
task_state: in-progress
priority: 3
size: S
parent: ds2-journal-end-trace-mismatch
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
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
