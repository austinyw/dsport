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

**Result (2026-12-07):** `ship` = `d34105d13` (fade fix `82d57ef31` + `d34105d13` from the still-open PR #2653, plus the buffered BCS read #2588) and `ship-install` rebuilt; main's post-merge suites on it (main `c208bcee`): DS1 163/163, DS2 28/28 with no reruns.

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

## DS2 suite result on the new ship-install (2026-12-07)
The "28/28" above came from a rerun after the `ds2_spell_conditions` fix. Main's post-merge baseline confirms it on a full run (`session.py status`, `build/baseline-ds2.txt`):
- DS2 (main `c208bcee`, game `d467e2a3`, 13:56): **28/28 in 177 s at -j4, no reruns**; the D2RG44 scenarios `ds2_death_clone_loot` 14 s, `ds2_death_give` 19 s, `ds2_allegiance` 20 s, `ds2_journal_end` 79 s.
- DS1 (same main, game `dbd07d8c`, 13:53): 163/163 in 787 s at -j4.
- At the 16-slot cap ([ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), 3 DS2 suite runs at -j16, `--retry 0`): 28/28, 28/28, 27/28 (the one failure `ds2_faction_staged`, an unrelated flake: [ds2-faction-staged-flaky](/tasks/ds2-faction-staged-flaky.md)).
- `ds2_portal_d2rg44` still starts with `pre_globals` (DS_AREA = 1067), so this suite does not exercise D2RG43's init; that run without `pre_globals` is left to [ds2-d2rg43-init-freeze](/tasks/ds2-d2rg43-init-freeze.md).
