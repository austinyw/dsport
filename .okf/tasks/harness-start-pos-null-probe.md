---
type: task
title: 'Harness: start.pos check skipped when the position probe gets no answer'
description: 'yes_no_exit passed for days with a start.pos the engine moved into a trigger box: the box opened a dialog, the probe timed out ("at": null) and the check was skipped.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Harness: start.pos probe without an answer

**Opened (agent, 2026-12-03):** from [ds1-exits-follow-calls](/tasks/ds1-exits-follow-calls.md). yes_no_exit started at [4896, 3820] in D1RG26; GemRB placed Player1 at [4808, 3738], inside the Move3 box, which opened S0601469 during the start setup. `SaveObjectLocation` then never ran within `probe_until` (DSHarness.py, the start.pos probe), `start_at` stayed None and the `START_POS_SLACK` check was skipped: the run reported `"at": null` and a NOTE about a dialog at start, and passed.

## Do
- When the probe gets no answer, report it (WARN or FAIL) instead of skipping the check, or read the position another way that works while a dialog is open.
- Run `--all` and fix the scenarios whose start.pos this exposes.

## Done when
A start.pos the engine moves is reported even when a dialog opens at the start.
