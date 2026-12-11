---
type: task
title: 'DS1 baseline regression: count_creatures_cap, lever_guards, set_door now fail on main'
description: 'main''s DS1 baseline lost 3 scenario(s) that passed before; merged since: art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [count_creatures_cap, lever_guards, set_door]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-11T07:29:34Z
---

# DS1 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `count_creatures_cap`, `lever_guards`, `set_door`
- Merged since the previous baseline: art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games
- Previous baseline: 2026-12-11 00:01:16 at main 91b62d428bba0607c75060f2b5d3281b75ddce4b (197/197 passed in 965s (-j4, 11 lib))
- This baseline: 2026-12-11 02:29:34 at main 68761bbf3d55389d1b5d3aa7aa3a9e1eb3a880ac (196/199 passed in 1053s (-j4, 11 lib), reruns 57s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Result (2026-12-11)
Not a flake: all three failed alone on a fresh build. Cause: ds2-bcs-size-remaining's bafbuild shared prefixes and
side calls emit `Continue()` blocks, and GemRB runs their instant actions (SetGlobal, `instant.ids`) before testing
the blocks below. D1RG1D11's lever prefix set GF095 = 1, so the close path (`!GF095 == 0`) matched in the same pass
and shut door 2181 again (set_door, lever_guards). D1RG1E's init set GN095 = 26 in the pre-call block before the
side-called GPL 200 blocks, all guarded by `GN095 == 255`, so no gladiators spawned (count_creatures_cap).
Fix: `bafbuild.instant_hits`. A prefix or side call whose instant actions write a variable (or allegiance) that a
trigger of the unit tests is put back inline. After the fix all 3 pass (`harness.py` each: 3/3, 8/8, 7/7). DS1 BAF
7.66 -> 8.23 MB (D1RG1D 471 -> 791 KB). Docs: translator-internals "Instant writes in Continue() blocks", pitfalls.
Follow-up: side-IF blocks can hold the same kind of instant writes: [bafbuild-side-if-instant-writes](/tasks/bafbuild-side-if-instant-writes.md).

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.
