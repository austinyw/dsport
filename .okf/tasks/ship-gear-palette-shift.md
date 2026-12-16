---
type: task
title: 'ship: cherry-pick GemRB #2649 (gear parts colour from their own stat bytes)'
description: 'The merged upstream gear-palette fix (#2649, 282f8c040) is not on the ship branch yet; sprite3d-gear-steel-flag-drop dropped the port workaround, so ship-install shows rendered gear pale until it is cherry-picked.'
status: draft
task_state: done
verify_none: GemRB-side change (ship branch and installs), no dsport build input; proved by pilot/sprite3d_gear on a build of 2b85ebaa2 and both suites on ship 5a5b6d48d (see Result)
priority: 6
size: S
parent: sprite3d-gear-steel-flag-drop
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, ship, sprites, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# ship: cherry-pick GemRB #2649 (gear parts colour from their own stat bytes)

Follow-up of [gear steel flag drop](/tasks/sprite3d-gear-steel-flag-drop.md); same procedure as [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md).

## Facts
- PR https://github.com/gemrb/gemrb/pull/2649 merged 2026-12-07 (merge `6e16a31c2`, PR commit `282f8c040`); `ship` (`d34105d13` on 2026-12-10) does not contain it (`merge-base --is-ancestor` exit 1).
- `items.py` no longer writes the 0.9.5 `STEEL_FLAG` workaround, so on today's `ship-install` the rendered gear (`sprite3d_gear`) is pal16 row 0 (pale). No `--all` scenario checks gear colour.
- The backport onto 0.9.5 was done once for the check in sprite3d-gear-steel-flag-drop (GemRB branch `tmp-ship-gearfix`, `597cafa0d` on `ship` `d34105d13`; its worktree and build were removed, so cherry-pick that commit or redo it): two conflicts. `CharAnimations::SetupColors`: master's `PaletteType::WEAPON` / `UnderType()` become `PAL_WEAPON` / `unsigned()`. `gemrb/CMakeLists.txt`: the test list differs from master (0.9.5 has no `Test_BucketPriorityQueue`, `Test_Game`), so add only `tests/core/Test_CharAnimations.cpp` if it builds against 0.9.5, else leave the test out and say so.
- Consider taking `ce1d9b8b5` ([upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md)) in the same round once it is merged.

## Done when
`ship` carries a signed `-x` cherry-pick of `282f8c040`, `ship-install` is rebuilt with no GemRB running, both suites pass on it, `sprite3d_gear` (with the rendered BAMs) shows steel weapons/helmet and a brown shield grip, and "The ship build" in [Building GemRB from source](/reference/gemrb-source-build.md) lists it.

## Progress (Claude worker, 2026-12-11)
- `gemrb-wt\ship` = `2b85ebaa2` (on `8171d1e7e`): signed (`%G?` = G) `-x` cherry-pick of `282f8c040`. Conflicts resolved as in
  `597cafa0d`: `CharAnimations.cpp` takes `PAL_WEAPON` / `unsigned()` (the same 6+/1- change); `gemrb/CMakeLists.txt` kept
  as on `ship` and `tests/core/Test_CharAnimations.cpp` left out, since 0.9.5 has no `tests/core/LiveGameFixture.h`
  (the commit body says so).
- Built into a separate install (`gemrb-build\ship-gear-install`, `SOURCE.txt` = `2b85ebaa2`; removed after the check),
  because 4 GemRB runs of other workers were using `ship-nogl-install` and `ship-install` is shared.
- Re-rendered MPFB + sword, axe, shield, helmet (`render_sprites.py --body mpfb --gear sword,axe,shield,helmet`),
  `sprite3d.py bam` + `install` into the worktree's game; `pilot/sprite3d_gear` on it (`DS_GEMRB=ship-gear-install`,
  `DS_GEMRB_NOGL=`, `--video hidden --stale-ok`): exit 0, every expect ok (run `20261211-173439-sprite3d_gear`).
  Shots match the "fixed" row of the earlier sheet: helmet and axe head grey steel, sword blade steel, shield and axe
  haft brown. Sheet: `D:\Downloads\gemrb\dsport\work\review\ship-gear-palette-shift\gear-ship-gear.png`.

## Open (needs a quiet machine)
Workers never take `needs-quiet`, and the shared installs were in use. Left, in an interactive session with no GemRB
and no workers running:
1. `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`, then the `ship-nogl` build with
   `-DOPENGL_BACKEND=None` (as in [ship-dim-spoken-choices](/tasks/ship-dim-spoken-choices.md)); both `SOURCE.txt` =
   `2b85ebaa2`.
2. `harness.py --all` and `harness.py --all --ds2` on main's game.
3. Add `2b85ebaa2` (#2649) to "The ship build" in [Building GemRB from source](/reference/gemrb-source-build.md).
User answer (2026-12-12): yes, set back to `open`; an interactive session (no workers, no GemRB running) takes
steps 1-3.

## Result (2026-12-16)
Steps 1-3 done together with [ship-hide-light-unsigned-wrap](/tasks/ship-hide-light-unsigned-wrap.md): both installs are
`5a5b6d48d` (`2b85ebaa2` plus #2683); DS1 270/271 (`dialog_self_move`, failing on main before), DS2 83/83; listed in
"The ship build". `sprite3d_gear` was not run again: its 2026-12-11 pass was on a build of the same commit.
