---
type: task
title: 'DS2 baseline regression: ds2_exit_d2rg01 now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: harness-shots-in-game, ds2-spellbook-icons, ds2-monster-attack-powers, difficulty-enemy-hp, ds2-clone-after-missing-getxy, baseline-regression-2026-12-11-1, music-opl-zero-dur-notes, ds2-windowed-c0000409-parallel-crash, gap-cond-money-computed, ui-journal-window, ds1-race12-persons, ship-dim-spoken-choices, difficulty-player-accuracy.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_exit_d2rg01]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-11T18:58:09Z
---

# DS2 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_exit_d2rg01`
- Merged since the previous baseline: harness-shots-in-game, ds2-spellbook-icons, ds2-monster-attack-powers, difficulty-enemy-hp, ds2-clone-after-missing-getxy, baseline-regression-2026-12-11-1, music-opl-zero-dur-notes, ds2-windowed-c0000409-parallel-crash, gap-cond-money-computed, ui-journal-window, ds1-race12-persons, ship-dim-spoken-choices, difficulty-player-accuracy
- Previous baseline: 2026-12-11 09:39:42 at main 7adc27c8d96282e6add23753b1c4c94af87502b2 (56/56 passed in 382s (-j4, 7 lib))
- This baseline: 2026-12-11 13:58:09 at main 7c2796bac65840ca47540cf55b683b802c1a8522 (58/59 passed in 389s (-j4, 7 lib), reruns 30s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (harness-shots-in-game, ds2-spellbook-icons, ds2-monster-attack-powers, difficulty-enemy-hp, ds2-clone-after-missing-getxy, baseline-regression-2026-12-11-1, music-opl-zero-dur-notes, ds2-windowed-c0000409-parallel-crash, gap-cond-money-computed, ui-journal-window, ds1-race12-persons, ship-dim-spoken-choices, difficulty-player-accuracy). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Result (Claude, 2026-12-11)
Not reproducible on main `16d2ef24` (game `1982a173` rebuilt in the worktree with `build_ds2.py b`): `ds2_exit_d2rg01` alone passes (Yes -> GF083 0->1, GN022 0->256, party in D2RG32), and `harness.py --ds2 --all` is 59/59 in 406 s (`ds2_exit_d2rg01` 17 s, quarantined 2/2). No game or tool file changed between the baseline commit `7c2796ba` and `16d2ef24`; the only change in between is `ship-install` / `ship-nogl-install` rebuilt at `8171d1e7e` (ship-dim-spoken-choices, commit `32b06061`), whose own DS2 run was also 59/59. The baseline failure (twice, chose Yes but the dialog stayed open: `trace var mismatch`, `steps finished while still in dialog`) therefore came from the earlier `ship-install` build or from its reinstall during the baseline run, not from a merged dsport change. No bisect needed; no fix.
