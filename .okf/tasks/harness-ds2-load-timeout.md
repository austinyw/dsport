---
type: task
title: 'Harness: DS2 scenarios time out under a full GemRB slot cap (load counted against the timeout)'
description: 'Under 9-15 concurrent GemRB instances, ds2_allegiance reaches ready at 53 s of its 60 s timeout and the D2RG44 trips of ds2_death_give/ds2_journal_end exceed 280-400 s; the 16-slot cap was calibrated on DS1 only.'
status: draft
task_state: rejected
parent: baseline-regression-2026-12-06-1
priority: 2
size: M
depends_on: []
touches: [tools/harness.py, tools/paths.py, tests/scenarios]
tags: [testing, harness, flaky, ds2]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
---

# DS2 scenarios time out under machine load

**Rejected as a duplicate (user, 2026-12-06):** merged into [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), which now carries these findings and options.

**Found by:** [baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md) (2026-12-06). Main's DS2
baseline lost 3 scenarios with no game change between baselines. All three were timeouts (numbers in the parent's
"Findings"):
- `ds2_allegiance`: `ready` at 52.9 s under load (16.4 s quiet) against `"timeout": 60`, which is counted from the
  scenario start, so area loading uses up most of it.
- `ds2_death_give`, `ds2_journal_end`: the trip to D2RG44 (27-60 MB creature scripts, see pitfalls) takes longer
  than the whole scenario timeout.

The machine-wide cap `paths.GEMRB_SLOTS = 16` was calibrated on the DS1 suite only
(`.okf/testing/harness-instance-cap.md`).

## Approach (pick after measuring)
1. Measure the DS2 suite at N = 4, 8, 12, 16 machine-wide instances, as in the DS1 calibration, and record the
   results in `.okf/testing/harness-instance-cap.md`.
2. Options: (a) start the in-game driver's scenario timeout at `ready`, with a separate generous load limit, so
   loading under load does not count against the steps; (b) make a DS2 instance count as more than one slot;
   (c) raise these scenarios' timeouts. Option (a) also helps DS1 scenarios with slow starts.

## Done when
- With the machine at its slot cap, `harness.py --all --ds2` passes these three without reruns. Back this with
  before/after numbers.
