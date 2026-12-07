---
type: task
title: 'DS2 baseline regression: ds2_death_clone_loot, ds2_death_give now fail on main'
description: 'main''s DS2 baseline lost 2 scenario(s) that passed before; merged since: store-harness-helpers, psionics-effects-psychokinesis, user-answers-2026-12-06c, user-answers-2026-12-06d, user-answers-2026-12-07, ds2-ai-heal-ally, read-first-pitfalls-usage-recheck.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_death_clone_loot, ds2_death_give]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-07T00:57:52Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

## Context
- Lost scenarios: `ds2_death_clone_loot`, `ds2_death_give`
- Merged since the previous baseline: store-harness-helpers, psionics-effects-psychokinesis, user-answers-2026-12-06c, user-answers-2026-12-06d, user-answers-2026-12-07, ds2-ai-heal-ally, read-first-pitfalls-usage-recheck
- Previous baseline: 2026-12-06 19:15:41 at main 231aef2a5dd6e8e8427f010af1d372529f6667d3 (25/25 passed in 413s (-j4), reruns 18s)
- This baseline: 2026-12-06 19:57:51 at main e89ea66561907b10f1c372f8178f1a47ac0b4889 (23/25 passed in 437s (-j4), reruns 525s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
