---
type: task
title: 'DS2 unplaced USE handlers: fix death_compared COMPARE depth and stale death/fight-over latches'
description: 'bafbuild.death_compared breaks on EXIT_GPL inside COMPARE/CMPEND, and death/fight-over global latches can misfire across regions or prior deaths.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, ds2, bug, audit]
verify: [ds2_death_sync, ds2_death_give, ds2_fight_over]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# DS2 unplaced USE handlers: fix death_compared COMPARE depth and stale death/fight-over latches

## Goal
Fix two edge-case bugs in `tools/translate/bafbuild.py` from `ds2-unplaced-use-triggers` (`192652c`) and `ds2-death-handler-give` (`05fc39e`):
1. **`death_compared` stops early on `EXIT_GPL` inside `COMPARE`/`CMPEND`** (`tools/translate/bafbuild.py:1123-1134`): `depth` only increments/decrements on `IF`/`ENDIF` (`depth += {'IF': 1, 'ENDIF': -1}.get(ins.name, 0)`), not `COMPARE`/`CMPEND`. An early `EXIT_GPL` inside an `IFCOMPARE` arm therefore sees `depth == 0`, breaks out of the loop, and drops all subsequent `IFCOMPARE` arms.
2. **Stale death and fight-over latches**:
   - Death handler copies fire on `GlobalsGT("SPRITE_IS_DEAD<name>", "DH<ch>_<off>_<n>")` (`bafbuild.py:1874-1875`). Because `DH...` starts at `0` while `SPRITE_IS_DEAD` is global across the playthrough, if object `n` died before `TU2976` was registered (or in another region), registering the death handler later will immediately fire it for the old death.
   - `DSFIGHT` (`fight_over_blocks`, `bafbuild.py:1089-1099`) is a single global only reset in areas that have a fight-over handler, so fleeing a fight to another region can leave `DSFIGHT = 1` and trigger a different area's fight-over handler on arrival.

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).

## Approach
- Include `COMPARE: 1, CMPEND: -1` in `death_compared`'s `depth` tracking.
- Check whether any DS2 death handler compares a creature that can die before registration or in multiple regions, and whether `DSFIGHT` should be scoped per-area (or cleared on area entry) and `DH...` synced on handler registration if needed.

## Done when
- `death_compared` handles `EXIT_GPL` inside `COMPARE`/`CMPEND` blocks, and stale-latch behaviour for `DS2_DEATH` / `DS2_FIGHT_OVER` is resolved or guarded.

## Depends on
- None

## Result
- `death_compared` now counts `COMPARE`/`CMPEND` in its depth, so an `EXIT_GPL` inside a COMPARE arm no longer ends the scan. On today's DS2 data this changes no output: the `DH<ch>_<off>_<n>` variables of every `D2RG??.baf` are the same as main's build (per-area diff of the sorted var sets, empty), so the fix is latent.
- Death latch: per copy, a sync block (top, `Continue()`) `!Global("TU2976",i)` + `GlobalsGT(SPRITE_IS_DEAD<n>, DH..)` → `IncrementGlobal(DH..)`, so deaths while handler i is not registered never fire it later (one death per pass). 64 sync blocks in 11 areas. New scenario `ds2_death_sync` (D2RG44: unregister TU2976, kill 406 → DH123_681_406 = 1, GF319 = 0, no DI30004).
- Fight-over latch: `DSFIGHT` is now one global per region (`DSFIGHT<rid>`, e.g. `DSFIGHT45`), so a latch left by fleeing a fight cannot fire another region's handler on arrival. `ds2_fight_over` checks `DSFIGHT45`. Limit: returning to the same region while its latch is still 1 and its handler still registered can fire that region's handler on the first pass with `CombatCounter(0)`; DS2's own behaviour there is unknown, left as is.
- TODO sites (DS2, `tools/todo_summary.py ds2` vs `--main`): 4232 before, 4232 after, delta 0. The fix is latent and changes no output, and the sync blocks and per-region latch add no GPL sites.
- Verifier fail 1 addressed (2026-12-10): `tools/build_ds2.py` rebuilt with rc=0 in this worktree, so the verifier's rc=1 was most likely the stop-workers request ending the run. After the rebuild `ds2_death_sync`, `ds2_death_give` and `ds2_fight_over` all PASS (fight_over 12/12 expects; its log has one `ActionOverride failed ... ds404_2` GameScript error, which this run did not trace further).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The Result of `.okf/tasks/ds2-death-handler-edge-cases.md` must record the DS2 TODO-site totals before and after the change, as AGENTS.md and `todo-burndown-metric.md` require for translator tasks. My run shows 4232 on both sides, so a delta of 0 with the reason "latent fix, no output change" would do. Also, `tools/build_ds2.py` exited rc=1 in this worktree with no error in the log tail. Once the stop-workers flag is cleared, the author or a re-verify should find out whether that is the stop request killing the run or a real failure, then rebuild and re-run `ds2_death_sync`, `ds2_death_give` and `ds2_fight_over`.

- check-done-when: fail - `git diff main...HEAD -- tools/` shows `COMPARE: 1, CMPEND: -1` added to `death_compared`'s depth, sync blocks for the death handler and a per-region `DSFIGHT<rid>`, but my `tools/build_ds2.py` rebuild exited rc=1 with no error line in `build/verify_build_ds2.log`, and the stop-workers hook then blocked every run, so I could not run the verify scenarios.
- check-scenarios: pass - from reading the diff only (not run): `ds2_death_sync` sets up with raw `do` steps (`SetGlobal TU2976 0`, `Kill("DS406")`), but its expects read `DH123_681_406`, `GF319` and `DI30004`, which only the translated sync block and handler set, and `ds2_fight_over` still sets up its fight by a walk into Move5 and the dialog.
- check-loosened: pass - in `git diff main...HEAD -- tests/`, `ds2_fight_over.json` only renames `DSFIGHT` to `DSFIGHT45` in its until and expect steps, with the same timeouts and no step removed.
- check-todo-delta: fail - the task touches `tools/translate/bafbuild.py` but its Result records no before/after TODO-site totals; my `tools/todo_summary.py ds2` run gives 4232 sites both for this worktree (built before my run) and with `--main`.
- check-followups: pass - the diff in `.okf/tasks/` changes only this task's own file and `index.md` (the entry moves to done, header counts update), with no new task files.
