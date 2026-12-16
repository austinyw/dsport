---
type: task
title: 'ship: cherry-pick the remaining merged upstream fixes (#2643, #2651, #2655, #2672, #2674, #2677, #2681, final #2653)'
description: 'Seven of our merged GemRB PRs from 2026-12-07 to 2026-12-12 are not on the ship branch, and #2653 is there only in its pre-review form; bring them over and rebuild both installs.'
status: draft
task_state: open
parent: ship-hide-light-unsigned-wrap
priority: 5
size: S
depends_on: []
touches: [.okf/reference/gemrb-source-build.md]
tags: [gemrb, ship, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-16T07:00:00Z
---

# ship: cherry-pick the remaining merged upstream fixes

Found by comparing `git log b33f0e7..ship` with our merged PRs (2026-12-16, `ship` = `5a5b6d48d`). Same procedure as
[ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md).

## Do
- For each PR first check that 0.9.5 has the bug (as #2634 did not); skip it with the reason if not. Merge order, local branches:
  #2651 `pr-text-action-param-overrun`, #2643 `pr-next-trigger-object-text`, #2655 `pr-upstream-all-pcs-dead-crash`,
  #2677 `pr-gear-colormod-index`, #2672 `pr-hotkey-callback-identity`, #2674 `pr-rest-cancels-death-window`,
  #2681 `pr-see-myself-invisible`.
- #2653: `ship` has the first two commits as submitted (`82d57ef31`, `d34105d13`); the merged PR has 4 (head `2b17633a5`).
  Compare and bring over what the review round added.
- Not listed, not checked: the PRs merged 2026-12-03/04 that `ship` also lacks (#2589, #2592, #2594, #2604, #2606, #2608,
  #2610). Take them only if 0.9.5 has the bug and the port can reach it.
- Cherry-pick with `-x` from the PR commits; with no GemRB running rebuild `ship` and `ship-nogl`; run both suites on main's
  game; record the new head in [Building GemRB from source](/reference/gemrb-source-build.md), "The ship build".

## Done when
Each PR above is on `ship` or has a recorded reason not to be, both installs carry the new head, and both suites pass on it
(scenarios already failing on main aside).
