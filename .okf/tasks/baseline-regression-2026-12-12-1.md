---
type: task
title: 'DS2 baseline regression: ds2_exit_d2rg01 now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: gemrb-live-mcp, live-mcp-followups, levelup-ds2-party, ds2-stone-seam, thief-stealth-mode, build-time-usage-survey, workers-gemrb-live, gap-setrecord-rest, ds2-ending-after-credits, items3d-icons, levelup-portrait-flag, art-adopt-free-animations, harness-garbage-scenarios-ingame-input, options-sound-row-ambients, hotkeys-in-stock-windows, weapon-break-offhand, levelup-training-powers-spells, ui-log-demo-buttons, art-concept-thrikreen-four-arms, art-free-gear-adopt, art-free-materials-adopt, ds2-weapon-to-hit-rule, stage-a-last-good-seed, ds1-dual-class-name-order, ui-portrait-column-hp-line-width, gate-lib-runner-run-tools, sprite3d-grime-pass, sprite3d-image-to-mesh.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios]
tags: [testing, regression, baseline]
verify: [ds2_exit_d2rg01, ds2_portrait_column_hide]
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

## Result
**Result (2026-12-12):** not a game regression: a timing race in the scenario. Rerun alone, `ds2_exit_d2rg01` failed 8 of 8 like the baseline: Yes in S0304D5A, then object 3508's NOORDERS encounter (GPL 45@0x0a46, guard `PN3508_1`) ran `ActionOverride(Player1,StartDialogOverride("S045D078"))` once Player1 was idle and its dialog dropped the reply's actions (`s045d078.dlg` loaded, no travel, no GF083). Bisected over the GUIScripts (only they changed behaviour; the old `gemrb/GUIScripts` passed on the same build): the old DSHotkeys.py (before hotkeys-in-stock-windows) passed 5 of 5; the new one passed only with all three of its changes disabled, and failed with any one or two disabled, though none of them runs in this scenario (no H press, no top window). So the change shifted timing, and the race, already tracked by [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md) (1 of 9 failures before), now loses every time. Fix: the scenario holds the loop off with `start.pre_globals` `PN3508_1 = 9`, as `ds2_portrait_column_hide` already does in the same area; 3 of 3 pass. ds2-exit-walk-in got this evidence; `ds2_portrait_column_hide`'s `about` no longer says this scenario keeps the loop on.

## Finish

### Finish refusal 1 (2026-12-12)

Reason: gate-failed rerun still failed: ds2:ds2_money_debt_repay
