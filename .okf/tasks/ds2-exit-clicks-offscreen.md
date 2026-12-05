---
type: task
title: 'DS2 suite: exit clicks land off screen in ds2_west_gate, ds2_exit_d2rg01, ds2_intr_first_visit, ds2_travel'
description: 'Since main moved past 1792fbb (DS2 receipt 13/17 with these four passing), the DS2 exit scenarios fail with "click: the target is off screen" / "dialog did not start", also when run alone. Find the commit and fix it.'
status: draft
task_state: open
parent: ds1-scroll-learning-int
priority: 2
size: M
touches: [tools/harness.py]
tags: [harness, ds2, scenarios]
verify: [ds2_west_gate, ds2_exit_d2rg01, ds2_intr_first_visit, ds2_travel]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 suite: exit clicks land off screen

## Context
Found by [ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md) (base 9d367f0 plus its commit, 2026-12-04 evening, machine busy with other workers).
`harness.py --all --ds2` failed 7/17: ds2_allegiance (crash 3221225477), ds2_death_give and ds2_journal_end
already fail in main's DS2 receipt (head 1792fbb, 14:43). New failures that passed in that receipt:

- ds2_exit_d2rg01, ds2_intr_first_visit, ds2_west_gate: fail when run alone too. Step "click: the target is
  off screen" (e.g. who [3240,4650], mouse [2880,4222], moved 1), then "dialog did not start".
- ds2_travel: same failure in the suite and alone once, then passed alone twice (flaky).

Not caused by the parent's change: with `build/ds2/override/intmod.2da` removed, ds2_west_gate and
ds2_exit_d2rg01 still fail (the parent touches no DS2 item).

Main itself fails: `harness.py --prove ds2_west_gate --ds2` ran it on main's built DS2 game (main dbe79c7,
2026-12-04 20:48) and it FAILed the same way. `DS_HARNESS_FPS=0` (no 30 fps cap) still fails, so 867d7cc is
not the cause. The finish suite gate compares with main's DS2 receipt from 1792fbb (14:43), where these
passed, so every DS2-touching branch is refused until this is fixed or main's DS2 receipt is refreshed.

## Approach
1. Suspects between 1792fbb and dbe79c7 (867d7cc ruled out): deb105a, 742163e, 92c6d6f, 61a7ff0. Run
   ds2_west_gate on a build of each (or on a quiet machine, in case it is load).
2. Fix the cause (e.g. wait for the scroll to settle in harness's click step at low fps), rerun the DS2 suite.

## Done when
The four scenarios pass in `harness.py --all --ds2`.
