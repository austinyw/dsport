---
type: task
title: 'DS1 baseline regression: clone_getxy_dialog now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: ds2-item-clone-potion-delivery, ds2-palette-cycling, ds2-object-magenta-repaint, resolve-cache-icon-decisions, missile-item-effect-ids, file-segmented-combat-music, baseline-regression-2026-12-17-1, music-segments-decisions, file-day-night-tasks, worktree-lazy-seeding, file-build-speed-tasks, build-speed-priority-2, file-claim-overlap-tasks, claims-allow-overlap, walk-jog-button, prepare-isover-submission, upstream-isover-tile-edge-submit, area3d-from-layout, inventory-paper-sheet, claim-conflict-metrics, ds1-intro-playback, build-worker-memory-profile, portraits-ship-painted.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/clone_getxy_dialog.json]
tags: [testing, regression, baseline]
verify: [clone_getxy_dialog]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-18T14:09:27Z
---

# DS1 baseline regression on main (2026-12-18)

**Opened (mainbuild, 2026-12-18):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `clone_getxy_dialog`
- Merged since the previous baseline: ds2-item-clone-potion-delivery, ds2-palette-cycling, ds2-object-magenta-repaint, resolve-cache-icon-decisions, missile-item-effect-ids, file-segmented-combat-music, baseline-regression-2026-12-17-1, music-segments-decisions, file-day-night-tasks, worktree-lazy-seeding, file-build-speed-tasks, build-speed-priority-2, file-claim-overlap-tasks, claims-allow-overlap, walk-jog-button, prepare-isover-submission, upstream-isover-tile-edge-submit, area3d-from-layout, inventory-paper-sheet, claim-conflict-metrics, ds1-intro-playback, build-worker-memory-profile, portraits-ship-painted
- Previous baseline: 2026-12-17 22:41:40 at main 7b9213524ee586d076766fec989bde38aef9914e (278/280 passed in 1444s (-j4, 12 lib), reruns 119s)
- This baseline: 2026-12-18 09:09:27 at main 630a18cf60e1ceb6e453299057ae03216d9c8e0e (284/285 passed in 1483s (-j4, 12 lib), reruns 17s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ds2-item-clone-potion-delivery, ds2-palette-cycling, ds2-object-magenta-repaint, resolve-cache-icon-decisions, missile-item-effect-ids, file-segmented-combat-music, baseline-regression-2026-12-17-1, music-segments-decisions, file-day-night-tasks, worktree-lazy-seeding, file-build-speed-tasks, build-speed-priority-2, file-claim-overlap-tasks, claims-allow-overlap, walk-jog-button, prepare-isover-submission, upstream-isover-tile-edge-submit, area3d-from-layout, inventory-paper-sheet, claim-conflict-metrics, ds1-intro-playback, build-worker-memory-profile, portraits-ship-painted). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result
- **Not a code bug; the scenario's expectation was outdated.** Rerun alone in this worktree: still FAIL (deterministic, `UNTIL timeout: Exists("DS1069")`), dialog path identical to the passing runs. The merge that changed it is `ds2-item-clone-potion-delivery` (d6e6075b): `actions.map_action` now turns CLONE of a carryable item (`C.item_res`) at the player's own GETXY cell into `GiveItemCreate`, so Tobrian's GPL 29@0x0e09 `CLONE(name(-1069), 2, gname[1], gname[2], ..)` became two `GiveItemCreate("DI01069",LastTalkedToBy,0,0,0)` in `G0290001.d` (checked in work/ds1/src/dlg). No creature DS1069 is made any more, by design (no creature that looks like an item).
- Fix: `clone_getxy_dialog` now expects what the player sees: no `DI01069` before, `NumItemsParty("DI01069",2)` (the two promised wine bottles in the pack) after, and `!Exists("DS1069")`. Run: PASS 3/3, 12s (before the edit: FAIL 1/2).
- Player-visible: the two bottles of wine (DI01069) appear in the party's inventory after Tobrian's "Here is the wine I promised." (NumItemsParty expectation).
