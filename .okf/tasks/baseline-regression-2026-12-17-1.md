---
type: task
title: 'DS1 baseline regression: backstab_immune_monster, thief_stealth_backstab now fail on main'
description: 'main''s DS1 baseline lost 2 scenario(s) that passed before; merged since: mac-launcher-app-bundle, build-disk-space-preflight, stamp-requests-toml, worker-performance-report, worker-automated-preflight, installer-shortcut-icon, psionics-fist-stat-route, ds2-level2-4-priest-spell-effects, translation-script-cache, items-type-by-base-row, ds2-import-ds1-party, worker-supervisor-claims, loot-window-ds-scrollbar, save-ston10l-warning, psionics-rank-slot-shift, diskspace-not-build-input, installer-mac-command-icon, pc-fist-1d2, ds-party-death-originals-check, ds1-carry-sum-decode.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [backstab_immune_monster, thief_stealth_backstab]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-18T03:41:40Z
---

# DS1 baseline regression on main (2026-12-17)

**Opened (mainbuild, 2026-12-17):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `backstab_immune_monster`, `thief_stealth_backstab`
- Merged since the previous baseline: mac-launcher-app-bundle, build-disk-space-preflight, stamp-requests-toml, worker-performance-report, worker-automated-preflight, installer-shortcut-icon, psionics-fist-stat-route, ds2-level2-4-priest-spell-effects, translation-script-cache, items-type-by-base-row, ds2-import-ds1-party, worker-supervisor-claims, loot-window-ds-scrollbar, save-ston10l-warning, psionics-rank-slot-shift, diskspace-not-build-input, installer-mac-command-icon, pc-fist-1d2, ds-party-death-originals-check, ds1-carry-sum-decode
- Previous baseline: 2026-12-17 14:45:18 at main 5821686c6eaeeb208195cb09974d10aa2725c7c3 (276/276 passed in 1418s (-j4, 12 lib))
- This baseline: 2026-12-17 22:41:40 at main 7b9213524ee586d076766fec989bde38aef9914e (278/280 passed in 1444s (-j4, 12 lib), reruns 119s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (mac-launcher-app-bundle, build-disk-space-preflight, stamp-requests-toml, worker-performance-report, worker-automated-preflight, installer-shortcut-icon, psionics-fist-stat-route, ds2-level2-4-priest-spell-effects, translation-script-cache, items-type-by-base-row, ds2-import-ds1-party, worker-supervisor-claims, loot-window-ds-scrollbar, save-ston10l-warning, psionics-rank-slot-shift, diskspace-not-build-input, installer-mac-command-icon, pc-fist-1d2, ds-party-death-originals-check, ds1-carry-sum-decode). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result

Result: the break came from merge pc-fist-1d2 (28dfb4c8), not a flake or a bug: the unarmed PC fist went from 1d4 to 1d2, and both scenarios fight unarmed at maximum dice. Thresholds updated to the new damage: thief_stealth_backstab plain hit 2, backstab 2x2 = 4 (min_damage 5->3, backstab 8->4); backstab_immune_monster spider 10 (crit 20), Djinn backstab 28 (threshold 40->25). Both pass on this branch (7/7 and 8/8 expects). Player-visible: the combat log's backstab damage numbers (Navo -> Djinn: Hit 4; Torvak -> Djinn: Hit 28).
