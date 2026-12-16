---
type: task
title: 'DS2 baseline regression: ds2_level1_priest_effects now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: ship-hide-light-unsigned-wrap, portraits-local-override.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_level1_priest_effects]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-16T10:13:52Z
---

# DS2 baseline regression on main (2026-12-16)

**Opened (mainbuild, 2026-12-16):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_level1_priest_effects`
- Merged since the previous baseline: ship-hide-light-unsigned-wrap, portraits-local-override
- Previous baseline: 2026-12-15 17:30:46 at main 211a5787eda0a82e065bc5c7cfa12737842cbb73 (83/83 passed in 524s (-j4, 7 lib))
- This baseline: 2026-12-16 05:13:52 at main 600bfadc2b379ac3f82d0273ef7bed22705ff79b (82/83 passed in 521s (-j4, 7 lib), reruns 114s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ship-hide-light-unsigned-wrap, portraits-local-override). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
