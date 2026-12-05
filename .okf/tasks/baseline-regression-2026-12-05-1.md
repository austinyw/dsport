---
type: task
title: 'DS1 baseline regression: place_effect now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: drmtxt2-upstream-mr-submit, worker-park-live-check, upstream-ctest-multiconfig, upstream-gear-colormod-index, upstream-sdl-movie-hang, verifier-smoke-bad, dualclass-drop-guicommon-patch, upstream-lint-macros-stale-base, ds2-roster-spells-records, case-insensitive-inputs, upstream-cmake-object-cast-check, upstream-hasinnateability-unused, doc-usage-after.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [place_effect]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-05T06:03:35Z
---

# DS1 baseline regression on main (2026-12-05)

**Opened (mainbuild, 2026-12-05):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `place_effect`
- Merged since the previous baseline: drmtxt2-upstream-mr-submit, worker-park-live-check, upstream-ctest-multiconfig, upstream-gear-colormod-index, upstream-sdl-movie-hang, verifier-smoke-bad, dualclass-drop-guicommon-patch, upstream-lint-macros-stale-base, ds2-roster-spells-records, case-insensitive-inputs, upstream-cmake-object-cast-check, upstream-hasinnateability-unused, doc-usage-after
- Previous baseline: 2026-12-04 23:17:38 at main 0ec844444866355b1986b5777e33d3fe54eb115c (134/134 passed in 2280s (-j4))
- This baseline: 2026-12-05 01:03:35 at main 8202e4c8de8d00cc310d0628661e7e86cd5b971b (133/134 passed in 3717s (-j4), reruns 11s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result (2026-12-05)
- Not a merge regression: a timing race. D1RG03's entry init (GF138 clear) sets `PD1RG03_ARM`, and the arm block sets TL32 = 1 a tick later, which can come after the scenario's `globals` clear of TL32.
- `pre_globals {"PD1RG03": 3}` does not help: the resume fallback resets it and the init reruns.
- Fix in `tests/scenarios/place_effect.json`: wait `until DS_AREA = 1003`, `until PD1RG03_ARM = 0`, then clear TL32 in a `py` step before the first expect. 4 of 4 lone runs pass; the pattern is noted in scenario-format.md (ArmSets race paragraph).

Closed (2026-12-05): merged as 03a8b73 but left `in-progress`; set `done`. The next main baseline confirms `place_effect` passes.
