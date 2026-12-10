---
type: task
title: 'DS1 baseline regression: psionics_psp_pool now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: psionics-effects-psychometabolism, installer-fetch-gemrb.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [psionics_psp_pool]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-10T06:46:00Z
---

# DS1 baseline regression on main (2026-12-10)

**Opened (mainbuild, 2026-12-10):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `psionics_psp_pool`
- Merged since the previous baseline: psionics-effects-psychometabolism, installer-fetch-gemrb
- Previous baseline: 2026-12-10 01:15:18 at main 6ab075eb48ab2c12886565576f3f8134edc9e53d (170/170 passed in 809s (-j4, 10 lib))
- This baseline: 2026-12-10 01:46:00 at main 9356f507a533b04e1af8fd2a084800ff47b4948c (170/171 passed in 847s (-j4, 10 lib), reruns 108s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (psionics-effects-psychometabolism, installer-fetch-gemrb). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.
