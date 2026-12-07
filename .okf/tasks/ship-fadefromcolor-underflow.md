---
type: task
title: 'ship: cherry-pick pr-fadefromcolor-underflow (2 commits) and rebuild ship-install'
description: 'Cherry-pick GlobalTimer::DoFadeStep underflow fix (f4e67e85a) and GlobalTimer::Update startTime fix (3100e2517) onto gemrb-wt/ship and rebuild ship-install so dsport validates against them.'
status: draft
task_state: done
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
The commits were rebased and reworded on 2026-12-07 (were `3751e2567`, `b24d77387`); these are the ones in PR #2653. They cherry-pick onto `ship` (`f0df97be6`) without conflicts.
1. In `D:\Downloads\gemrb\gemrb-wt\ship`, cherry-pick with `-x` (signed):
   - `f4e67e85a` (`GlobalTimer::DoFadeStep: clamp fadeFromCounter instead of fadeToCounter`)
   - `3100e2517` (`GlobalTimer::Update: update startTime while fading or shaking`)
2. With no GemRB running (`needs-quiet`): rebuild `ship-install` with `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`.
3. Run `harness.py --all` and `harness.py --all --ds2` on main's game to confirm both suites pass on the new `ship-install`.
4. Record the new `ship` head and commits in [Building GemRB from source](/reference/gemrb-source-build.md) ("The ship build").

## Done when
`ship-install` carries both commits, both suites pass on it, and `gemrb-source-build.md` lists the new `ship` head.

## Result (Claude, 2026-12-07)
Done together with the buffered BCS read (#2588, merged upstream as `41d4b966d`, never cherry-picked until now). `ship` = `d34105d13`: `e7bfb4b8b` CacheScript mapped read (backport: 0.9.5 keeps `ResponseBlock*`, so the conflict was one line, `ReadResponseBlock(stream.get())`), `82d57ef31` and `d34105d13` (from `f4e67e85a`, `3100e2517`), all `-x`, signed. `ship-install` rebuilt with no GemRB running.
- D2RG44 scenarios, quiet machine, -j2: `ds2_death_give` 49 -> 19 s, `ds2_journal_end` 107 -> 80 s, `ds2_allegiance` 27 -> 21 s.
- D2RG43 init (the `ds2_portal_d2rg44` probe without `pre_globals`): no longer freezes on `ship-install`.
- Suites on main's game: DS1 163/163 (`chargen_clicks` passed on rerun); DS2 27/28 first: `ds2_spell_conditions` cast Cure Serious Wounds 1.5 s after the new game started, while D2RG32's init (now with real-length fades) still ran, and Player2 stayed at 1 HP (3 of 3). The scenario now waits for `DS_AREA` = 1050 and `PD2RG32` = 0 (set after the init's closing fade): 4 of 4 passes, then DS2 28/28.
- Recorded in [Building GemRB from source](/reference/gemrb-source-build.md) and the BCS note in [GemRB reference](/reference/gemrb-reference.md).
