---
type: task
title: 'DS2 baseline regression: ds2_death_clone_loot, ds2_death_give now fail on main'
description: 'main''s DS2 baseline lost 2 scenario(s) that passed before; merged since: store-harness-helpers, psionics-effects-psychokinesis, user-answers-2026-12-06c, user-answers-2026-12-06d, user-answers-2026-12-07, ds2-ai-heal-ally, read-first-pitfalls-usage-recheck.'
status: draft
task_state: done
priority: 1
size: S
depends_on: [/tasks/ds2-temple-creature-script-size.md, /tasks/ds2-d2rg44-load-hang.md]
touches: []
tags: [testing, regression, baseline]
verify: [ds2_death_clone_loot, ds2_death_give]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-07T00:57:52Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

**Result (2026-12-07):** closed, same cause as [-1](/tasks/baseline-regression-2026-12-06-1.md): D2RG44 script loading under load, fixed by [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and ship's buffered BCS read (#2588), measured in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). Main's post-merge DS2 baseline (2026-12-07 13:56, main c208bcee): 28/28 in 177 s at -j4, no reruns; `ds2_death_clone_loot` 14 s (was 213 s of its 240 s on a quiet pass), `ds2_death_give` 19 s. At the 16-slot cap (3 runs at -j16, `--retry 0`) both passed every run (`ds2_death_clone_loot` 19 s in run 1).

## Context
- Lost scenarios: `ds2_death_clone_loot`, `ds2_death_give`
- Merged since the previous baseline: store-harness-helpers, psionics-effects-psychokinesis, user-answers-2026-12-06c, user-answers-2026-12-06d, user-answers-2026-12-07, ds2-ai-heal-ally, read-first-pitfalls-usage-recheck
- Previous baseline: 2026-12-06 19:15:41 at main 231aef2a5dd6e8e8427f010af1d372529f6667d3 (25/25 passed in 413s (-j4), reruns 18s)
- This baseline: 2026-12-06 19:57:51 at main e89ea66561907b10f1c372f8178f1a47ac0b4889 (23/25 passed in 437s (-j4), reruns 525s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Findings (2026-12-06, worker): not a code regression, machine load (fourth time, same as -1, -2 and -3)
- No change between the passing (231aef2a) and failing (e89ea665) baselines touches D2RG44 or its loading.
  `git diff --stat 231aef2a e89ea665 -- . ':!.okf'` has 13 files: `DSHarness.py` / `harness.py` (a `right` flag
  on press/click steps), `DSStore.py`, `pregens.py` and `build_game.py` (psionic SPLs take the game's
  `projectl.ids`), `spells.py`, and DS1 scenarios (stores, identify, taverns, psychokinesis). `ds2-ai-heal-ally`
  merged no code in this range.
- Same signature: `do LeaveAreaLUA("D2RG44",...)` at about 10 s, then nothing until the timeout
  (`ds2_death_give` 282 s "no done event", `ds2_death_clone_loot` 242-252 s "timeout"; run.log stops while
  D2RG44 loads). 9 `gemrb.exe` were running when this was checked.
- `ds2_death_clone_loot` on main's run history (build/harness/runs): FAIL 16:15, 17:53, 18:02; PASS 19:12 in
  213 s of its 240 s timeout (the previous baseline); FAIL 19:46, 19:53. It passes only when the machine is quiet,
  with under 30 s to spare.
- No bisect: there is no game change to bisect. The cause is the open task
  [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). No new task.
- Following the user's answer on -3 (leave it open until the cause is known; waits on
  ds2-temple-creature-script-size and ds2-d2rg44-load-hang, then a suite run on main decides): left open with
  those as `depends_on`.
- Rerun alone in this worktree (full DS2 build of main cd6b9fc9, 8 other `gemrb.exe` running):
  `ds2_death_give` FAIL 0/0 282 s, "no done event (crash? exit code 1)", last event `do LeaveAreaLUA("D2RG44",...)`
  (run 20261206-210445). Not rerun: `ds2_death_clone_loot` (same entry into D2RG44, see its history above).
