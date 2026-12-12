---
type: task
title: 'DS2 baseline regression: ds2_exit_d2rg01 now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: gemrb-live-mcp, live-mcp-followups, levelup-ds2-party, ds2-stone-seam, thief-stealth-mode, build-time-usage-survey, workers-gemrb-live, gap-setrecord-rest, ds2-ending-after-credits, items3d-icons, levelup-portrait-flag, art-adopt-free-animations, harness-garbage-scenarios-ingame-input, options-sound-row-ambients, hotkeys-in-stock-windows, weapon-break-offhand, levelup-training-powers-spells, ui-log-demo-buttons, art-concept-thrikreen-four-arms, art-free-gear-adopt, art-free-materials-adopt, ds2-weapon-to-hit-rule, stage-a-last-good-seed, ds1-dual-class-name-order, ui-portrait-column-hp-line-width, gate-lib-runner-run-tools, sprite3d-grime-pass, sprite3d-image-to-mesh.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_exit_d2rg01]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-12T12:15:09Z
---

# DS2 baseline regression on main (2026-12-12)

**Opened (mainbuild, 2026-12-12):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_exit_d2rg01`
- Merged since the previous baseline: gemrb-live-mcp, live-mcp-followups, levelup-ds2-party, ds2-stone-seam, thief-stealth-mode, build-time-usage-survey, workers-gemrb-live, gap-setrecord-rest, ds2-ending-after-credits, items3d-icons, levelup-portrait-flag, art-adopt-free-animations, harness-garbage-scenarios-ingame-input, options-sound-row-ambients, hotkeys-in-stock-windows, weapon-break-offhand, levelup-training-powers-spells, ui-log-demo-buttons, art-concept-thrikreen-four-arms, art-free-gear-adopt, art-free-materials-adopt, ds2-weapon-to-hit-rule, stage-a-last-good-seed, ds1-dual-class-name-order, ui-portrait-column-hp-line-width, gate-lib-runner-run-tools, sprite3d-grime-pass, sprite3d-image-to-mesh
- Previous baseline: 2026-12-12 02:39:10 at main fc6795debd892fabc959ceb4f9e20d00ce18faa3 (64/64 passed in 445s (-j4, 7 lib))
- This baseline: 2026-12-12 07:15:08 at main 704e3e813f9719ec199efde6d4623647c4383c1a (65/66 passed in 456s (-j4, 7 lib), reruns 31s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (gemrb-live-mcp, live-mcp-followups, levelup-ds2-party, ds2-stone-seam, thief-stealth-mode, build-time-usage-survey, workers-gemrb-live, gap-setrecord-rest, ds2-ending-after-credits, items3d-icons, levelup-portrait-flag, art-adopt-free-animations, harness-garbage-scenarios-ingame-input, options-sound-row-ambients, hotkeys-in-stock-windows, weapon-break-offhand, levelup-training-powers-spells, ui-log-demo-buttons, art-concept-thrikreen-four-arms, art-free-gear-adopt, art-free-materials-adopt, ds2-weapon-to-hit-rule, stage-a-last-good-seed, ds1-dual-class-name-order, ui-portrait-column-hp-line-width, gate-lib-runner-run-tools, sprite3d-grime-pass, sprite3d-image-to-mesh). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.
