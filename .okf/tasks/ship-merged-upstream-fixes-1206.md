---
type: task
title: 'ship: cherry-pick the 11 upstream fixes merged 2026-12-05/06 and rebuild ship-install'
description: 'Bring #2616, #2620, #2626, #2628, #2632, #2634, #2637, #2639, #2641, #2645 and #2647 (all merged into GemRB master) onto the ship branch and rebuild ship-install, so the port validates against them now.'
status: draft
task_state: done
verify_none: GemRB-side change (ship branch and ship-install), no dsport build input; proved by the NextTriggerObject demo probe and both suites run on main's game b4c4e0c8 with the new ship-install (see Result)
priority: 3
size: S
depends_on: []
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, claude-only, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T22:00:00Z
---

# ship: cherry-pick the upstream fixes merged 2026-12-05/06

Second round of [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md) (same procedure). Filed by [upstream-pr-sync-1206](/tasks/upstream-pr-sync-1206.md) after the user reported all PRs merged. Folds in the proposed [ship-next-trigger-object](/tasks/ship-next-trigger-object.md) (#2616 alone), which [creature-spell-area-score](/tasks/creature-spell-area-score.md) waits for.

## Do
- Cherry-pick with `-x` from the PR head commits (not the merges) onto `D:\Downloads\gemrb\gemrb-wt\ship` (now `db591ffa3`), in merge order: #2620 `debb64df5`, then #2647 (`pr-bcs-truncated-eof`, `900dfe4c8`, stacked on #2620), #2616 (`f65b4695f`, `93a1d54c8`), #2626 (`pr-makedirectories-drive-root`, 2 commits to `f7f4505d9`), #2628 `bb414ac8f`, #2632 `df8fd3bdd`, #2634 `31b558e2f`, #2637 `1ee9b571d`, #2639 `31bd34e3e`, #2641 `1493343de`, #2645 `e71001db2`. Skip #2630 (`a09249002` is already on `ship`). Resolve conflicts against 0.9.5 and note any commit that needs a backport change (#2616 changed `TF_*` into an enum; #2628 is CMake only).
- With no GemRB running: `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`, then `harness.py --all` and `--all --ds2` on main's game.
- Record the new `ship` head and its commits in [Building GemRB from source](/reference/gemrb-source-build.md), "The ship build".
- File a workaround-drop task for each port workaround these fixes make unneeded (for example the HaveAnySpells or equip-shield ones, if the port has any). ([ship-next-trigger-object](/tasks/ship-next-trigger-object.md) was rejected as a duplicate of this task, 2026-12-06.)

## Done when
`ship-install` carries all eleven, both suites pass on it (known flakes aside), a probe BAF shows `NextTriggerObject(X) Range(Y,r)` measuring from X, and the reference lists the commits.

## Result (2026-12-07)
- `ship` `db591ffa3` -> `f0df97be6`: 12 signed `-x` cherry-picks from the PR commits, merge order: `a714e625c` #2620, `888fd1409` #2647, `70ac583de` + `adebb96ca` #2616, `d40006cd0` + `7620c9165` #2626, `4713c0846` #2628, `8891a0a69` #2632, `25a88e47a` #2637, `ba4a34ec6` #2639, `e56b551af` #2641, `f0df97be6` #2645. So ten of the eleven: **#2634 skipped**, 0.9.5's `GemRB.SaveGame` has no preview argument (the bug is not there).
- Backport changes (master `Holder<>` vs 0.9.5 raw pointers): #2620 keeps `ResponseSet*` / `new ResponseBlock`; #2647 drops `CacheScript`'s extra `ReadLine` and `Release()`s the response set when the closing `CR` is missing; #2616 `Trigger::senderObject` is a raw `Object*` freed in `~Trigger`, and a second pending NextTriggerObject deletes the first; #2616's second commit resolved onto the `TF_NEXT_OBJECT` flag cleanly. 0.9.5's `ReadLine` returns `DataStream::Error` at the end of the stream, as master's.
- Build: `gemrb_build.py ... ship ship` ok (configure 7 s, build 47 s, install 16 s). #2628 needed `cmake -U HAVE_LDEXPF <build dir>` and a rebuild: the cached failed check survived; then `HAVE_LDEXPF=1` and `plugins\BIKPlayer.dll` is installed (47 pdbs).
- Probe: `tools/gemrb_next_trigger_object_test.py ship-install ship-<id>` for 16608 (0x40E0) and 16640 (0x4100): `NextTriggerObject(Player1) Range(Player1,1)` runs `Range` with Sender protagon and fires DayNight; the control `Range` from the area (Wait) and `NextTriggerObject("NoSuchObj") True()` (SmallWait) never fire; no unhandled trigger for 0x4100 (`build/ntotest/ship-*/run.log`).
- Suites on main's game b4c4e0c8 with the new `ship-install` (run logs load `ship-install\plugins`): DS1 154/154 in 774 s, DS2 27/27 in 486 s (`ds2_death_clone_loot`, `ds2_death_give` passed on rerun; baseline 154/154, 27/27).
- Docs: [Building GemRB from source](/reference/gemrb-source-build.md) "The ship build", [Repository layout](/reference/repository-layout.md), `gemrb-facts.md` (HasInnateAbility, NextTriggerObject, EquipItem shield).
- Workaround-drop tasks filed: [range-mirror-native-nto](/tasks/range-mirror-native-nto.md), [dscombat-haveanyspells](/tasks/dscombat-haveanyspells.md), [items-worn-code-blank](/tasks/items-worn-code-blank.md). Unblocks [creature-spell-area-score](/tasks/creature-spell-area-score.md).
