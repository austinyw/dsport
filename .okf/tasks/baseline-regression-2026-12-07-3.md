---
type: task
title: 'DS1 baseline regression: click_far_object, click_look, click_use_creature, creature_equipment, creature_spell_damage, creature_spell_memorize, creature_spell_pick, creature_spell_touch, death_unconscious_band, dialog_trace_stale now fail on main'
description: 'main''s DS1 baseline lost 10 scenario(s) that passed before; merged since: ds2-rg39-passage-facing, monster-immunities-from-pdfs, journal-escape-stones-ends, upstream-rest-cancels-death-window.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [.okf/tasks/]
tags: [testing, regression, baseline]
verify: [click_far_object, click_look, click_use_creature, creature_equipment, creature_spell_damage, creature_spell_memorize, creature_spell_pick, creature_spell_touch, death_unconscious_band, dialog_trace_stale]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-07T23:49:12Z
---

# DS1 baseline regression on main (2026-12-07)

**Opened (mainbuild, 2026-12-07):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `click_far_object`, `click_look`, `click_use_creature`, `creature_equipment`, `creature_spell_damage`, `creature_spell_memorize`, `creature_spell_pick`, `creature_spell_touch`, `death_unconscious_band`, `dialog_trace_stale`
- Merged since the previous baseline: ds2-rg39-passage-facing, monster-immunities-from-pdfs, journal-escape-stones-ends, upstream-rest-cancels-death-window
- Previous baseline: 2026-12-07 18:16:21 at main 3d98788f48c05402532e494ebe20ed654da992bd (164/164 passed in 809s (-j4, 8 lib))
- This baseline: 2026-12-07 18:49:12 at main 8f9e98223d97c5e7601b4bfe24ce0336a982a67c (incomplete (killed?): exit 4294967295, 40 scenarios reported, no summary line)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ds2-rg39-passage-facing, monster-immunities-from-pdfs, journal-escape-stones-ends, upstream-rest-cancels-death-window). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Result (2026-12-07)
- Not a regression: the baseline run was killed. `build/rebuild.log`: the DS1 suite started 18:45:09 and ended 18:49:12 with exit 4294967295 (-1) after 40 of 164 scenarios; the DS2 suite started 18:49:14 and died 8 s later with 0 reported. The 10 failures are all 18:47-18:48, GemRB exiting with code 1 mid-step and no crash line in `run.log` (e.g. creature_spell_damage: "no done event (crash? exit code 1)" right after its first dialog), the pattern of processes being killed. No worker stop (`work/workers.stop`) or force entry at that time; what killed them is not logged.
- Rerun on this worktree's fresh DS1 build (main's sources, 438cf176 + docs): `harness.py --all -j 4 <the 10>` 10/10 passed in 56 s.
- Root cause on our side: mainbuild files a regression task from an incomplete (killed) baseline: [baseline-skip-incomplete-run](/tasks/baseline-skip-incomplete-run.md). Main's baseline is requeued with `session.py rebuild` after this merge.
