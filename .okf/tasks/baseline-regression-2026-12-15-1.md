---
type: task
title: 'DS2 baseline regression: ds2_level1_priest_effects now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: turnaround-ds1-00235-market-stall, turnaround-ds1-00236-market-stall, turnaround-ds1-00260-bonfire, turnaround-ds1-00195-human-male, turnaround-ds1-00217-well, turnaround-ds1-00223-stone-golem, turnaround-ds1-00239-warrior, turnaround-ds1-00241-bone-wall, turnaround-ds1-00256-tent, turnaround-ds1-00258-dwarf-warrior, turnaround-ds1-00261-fire-cauldron, turnaround-ds1-00262-tent, turnaround-ds1-00263-stone-arch, turnaround-ds1-00272-skeleton, turnaround-ds1-00274-skeleton, turnaround-ds1-00275-skeleton, art-turnarounds-qwen, baseline-regression-2026-12-14-1.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/ds2_level1_priest_effects.json]
tags: [testing, regression, baseline]
verify: [ds2_level1_priest_effects]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-15T19:09:22Z
---

# DS2 baseline regression on main (2026-12-15)

**Opened (mainbuild, 2026-12-15):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_level1_priest_effects`
- Merged since the previous baseline: turnaround-ds1-00235-market-stall, turnaround-ds1-00236-market-stall, turnaround-ds1-00260-bonfire, turnaround-ds1-00195-human-male, turnaround-ds1-00217-well, turnaround-ds1-00223-stone-golem, turnaround-ds1-00239-warrior, turnaround-ds1-00241-bone-wall, turnaround-ds1-00256-tent, turnaround-ds1-00258-dwarf-warrior, turnaround-ds1-00261-fire-cauldron, turnaround-ds1-00262-tent, turnaround-ds1-00263-stone-arch, turnaround-ds1-00272-skeleton, turnaround-ds1-00274-skeleton, turnaround-ds1-00275-skeleton, art-turnarounds-qwen, baseline-regression-2026-12-14-1
- Previous baseline: 2026-12-14 18:40:30 at main 10713ada72a5ad6727d634a9ce07275825713110 (81/81 passed in 511s (-j4, 7 lib))
- This baseline: 2026-12-15 14:09:22 at main 130f4566728f8e4841e73b64e7b25108f9cb3773 (80/81 passed in 530s (-j4, 7 lib), reruns 113s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (turnaround-ds1-00235-market-stall, turnaround-ds1-00236-market-stall, turnaround-ds1-00260-bonfire, turnaround-ds1-00195-human-male, turnaround-ds1-00217-well, turnaround-ds1-00223-stone-golem, turnaround-ds1-00239-warrior, turnaround-ds1-00241-bone-wall, turnaround-ds1-00256-tent, turnaround-ds1-00258-dwarf-warrior, turnaround-ds1-00261-fire-cauldron, turnaround-ds1-00262-tent, turnaround-ds1-00263-stone-arch, turnaround-ds1-00272-skeleton, turnaround-ds1-00274-skeleton, turnaround-ds1-00275-skeleton, art-turnarounds-qwen, baseline-regression-2026-12-14-1). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Result
- Done (2026-12-15): `ds2_level1_priest_effects` failed under `-j4` CPU load because Shillelagh (`DSSP127`) lasts 66 game seconds (`4+7` rounds) while the scenario waited a fixed wall-clock `{"wait": 70000}`, which fell short whenever GemRB's tick rate dipped below 1.0× real time. Replaced the fixed wait with `{"until": "!HasItem(\"DI06975\",Player2)", "timeout": 120000}` and raised scenario timeout to `240s`. DS2 finish gate passed 13/13 (`ds2_level1_priest_effects` passed in 113s under `-j4`).
