---
type: task
title: 'DS1 baseline regression: monster_stats_ds1 now fails on main'
description: 'main''s DS1 baseline lost 1 scenario(s) that passed before; merged since: ds1-rogue-shaman-ssurran, kb-section-output-size, okf-task-frontmatter-yaml, ship-gear-palette-shift, task-file-read-share, harness-released-gemrb-cwd, installer-gemrb-linux-fetch, psionic-power-icons, creature-spell-range-stepback, ds2-automap-marker-stretch, ds1-material-to-hit, ds1-pc-record-ac-dex, art-trial-free-animations, sprite3d-kiln-trial, art-trial-free-creatures.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/monster_stats_ds1.json]
tags: [testing, regression, baseline]
verify: [monster_stats_ds1]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-12T00:23:03Z
---

# DS1 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `monster_stats_ds1`
- Merged since the previous baseline: ds1-rogue-shaman-ssurran, kb-section-output-size, okf-task-frontmatter-yaml, ship-gear-palette-shift, task-file-read-share, harness-released-gemrb-cwd, installer-gemrb-linux-fetch, psionic-power-icons, creature-spell-range-stepback, ds2-automap-marker-stretch, ds1-material-to-hit, ds1-pc-record-ac-dex, art-trial-free-animations, sprite3d-kiln-trial, art-trial-free-creatures
- Previous baseline: 2026-12-11 17:32:23 at main ef0dbde95340b11c2321550c49f5197960d13148 (223/223 passed in 1201s (-j4, 11 lib))
- This baseline: 2026-12-11 19:23:03 at main 952c6c2767b23e5461a4dfd44442fc68968b7c81 (224/225 passed in 1190s (-j4, 11 lib), reruns 11s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ds1-rogue-shaman-ssurran, kb-section-output-size, okf-task-frontmatter-yaml, ship-gear-palette-shift, task-file-read-share, harness-released-gemrb-cwd, installer-gemrb-linux-fetch, psionic-power-icons, creature-spell-range-stepback, ds2-automap-marker-stretch, ds1-material-to-hit, ds1-pc-record-ac-dex, art-trial-free-animations, sprite3d-kiln-trial, art-trial-free-creatures). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

**Result (2026-12-11):** not a flake and not a bug: ds1-material-to-hit (2d3ccd5f) gives DS1 non-metal weapons DSUN's 6868:0411 to-hit penalty; Chaero (DS41) wields a Long Sword (base 81, material 1 bone, -1), so his THAC0 is 18 + 2 stars + 1 = 21 (live value in the failing baseline run). That merge updated creature_equipment but missed monster_stats_ds1; the scenario now expects 21 and passes (build/harness/runs/20261211-193000-monster_stats_ds1).
