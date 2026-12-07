---
type: task
title: 'ship: cherry-pick the 11 upstream fixes merged 2026-12-05/06 and rebuild ship-install'
description: 'Bring #2616, #2620, #2626, #2628, #2632, #2634, #2637, #2639, #2641, #2645 and #2647 (all merged into GemRB master) onto the ship branch and rebuild ship-install, so the port validates against them now.'
status: draft
task_state: open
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
