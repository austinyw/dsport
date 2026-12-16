---
type: task
title: 'ship: cherry-pick GemRB #2683 (TryToHide light modifier) and rebuild both installs'
description: 'The merged upstream fix for hiding on dark spots (#2683, a8370210f) goes onto the ship branch; ship-install and ship-nogl-install are rebuilt from it.'
status: draft
task_state: done
verify_none: GemRB-side change (ship branch and installs), no dsport build input; proved by the BG2:EE hide test and both suites on the new ship-install (see Result)
priority: 3
size: S
depends_on: []
touches: [.okf/reference/gemrb-source-build.md, .okf/reference/gemrb-reference.md, .okf/reference/repository-layout.md, .okf/tasks/ship-gear-palette-shift.md]
tags: [gemrb, ship, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-16T07:00:00Z
---

# ship: cherry-pick GemRB #2683 and rebuild

User request (2026-12-16): #2683 was merged (2026-12-15, merge `5a9dff654`); put it onto the `ship` branch.
Same procedure as [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md).

## Result (2026-12-16)
- `ship` `2b85ebaa2` -> `5a5b6d48d`: signed `-x` cherry-pick of `a8370210f`. One context conflict (master has other
  constants next to `ref_lightness`); the three changed lines are the PR's, no backport change.
- `ship` and `ship-nogl` (`-DOPENGL_BACKEND=None`) rebuilt and installed with no GemRB running; both `SOURCE.txt` =
  `5a5b6d48d83bcd641179a82d52f29ab85af467c5`. They were at `8171d1e7e`, so this also installed #2649 (`2b85ebaa2`) and
  closes [ship-gear-palette-shift](/tasks/ship-gear-palette-shift.md).
- `tools/gemrb_hide_light_bg2ee_test.py` on `ship-install`, stock BG2:EE, hide skill 25: dark spot 22/60 (expected ~28%;
  unfixed master 60/60), bright spot 19/60 (expected ~22%).
- Suites on main's game `64100a99`: DS1 270/271 in 1401 s (`dialog_self_move` fails, also on rerun; it fails the same in
  main's baseline on the previous build, [baseline-regression-2026-12-15-2](/tasks/baseline-regression-2026-12-15-2.md)),
  DS2 83/83 in 519 s.
- Follow-up filed: [ship-merged-upstream-fixes-1216](/tasks/ship-merged-upstream-fixes-1216.md), the other merged PRs of
  ours that `ship` lacks.
