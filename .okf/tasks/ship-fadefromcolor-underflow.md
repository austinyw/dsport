---
type: task
title: 'ship: cherry-pick pr-fadefromcolor-underflow (2 commits) and rebuild ship-install'
description: 'Cherry-pick GlobalTimer::DoFadeStep underflow fix (3751e2567) and GlobalTimer::Update startTime fix (b24d77387) onto gemrb-wt/ship and rebuild ship-install so dsport validates against them.'
status: draft
task_state: open
priority: 3
size: S
parent: upstream-fadefromcolor-underflow
depends_on: [/tasks/upstream-fadefromcolor-underflow.md]
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, needs-quiet]
generated:
  by: antigravity/gemini
  at: 2026-12-07T09:25:00Z
---

# ship: cherry-pick `pr-fadefromcolor-underflow` and rebuild `ship-install`

Requested by user in [upstream-fadefromcolor-underflow](/tasks/upstream-fadefromcolor-underflow.md).

## Do
1. In `D:\Downloads\gemrb\gemrb-wt\ship`, cherry-pick with `-x` (signed):
   - `3751e2567` (`GlobalTimer::DoFadeStep: clamp fadeFromCounter instead of fadeToCounter`)
   - `b24d77387` (`GlobalTimer::Update: update startTime while fading or shaking`)
2. With no GemRB running (`needs-quiet`): rebuild `ship-install` with `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`.
3. Run `harness.py --all` and `harness.py --all --ds2` on main's game to confirm both suites pass on the new `ship-install`.
4. Record the new `ship` head and commits in [Building GemRB from source](/reference/gemrb-source-build.md) ("The ship build").

## Done when
`ship-install` carries both commits, both suites pass on it, and `gemrb-source-build.md` lists the new `ship` head.
