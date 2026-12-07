---
type: task
title: 'DS2 baseline regression: ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 2 scenario(s) that passed before; merged since: ds2-spell-durations-exe, sprite3d-thrikreen-model-rework, touches-scenario-dir-new-file.'
status: draft
task_state: done
priority: 1
size: S
depends_on: [/tasks/ds2-temple-creature-script-size.md, /tasks/ds2-d2rg44-load-hang.md]
touches: []
tags: [testing, regression, baseline, needs-quiet]
verify: [ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T20:33:00Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

**Result (2026-12-07):** closed, same cause as [-1](/tasks/baseline-regression-2026-12-06-1.md): D2RG44 script loading under load, fixed by [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and ship's buffered BCS read (#2588), measured in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). Main's post-merge DS2 baseline (2026-12-07 13:56, main c208bcee): 28/28 in 177 s at -j4, no reruns; `ds2_death_give` 19 s, `ds2_journal_end` 79 s. At the 16-slot cap (3 runs at -j16, `--retry 0`) both passed every run (24-25 s and 85-86 s).

## Context
- Lost scenarios: `ds2_death_give`, `ds2_journal_end`
- Merged since the previous baseline: ds2-spell-durations-exe, sprite3d-thrikreen-model-rework, touches-scenario-dir-new-file
- Previous baseline: 2026-12-06 14:48:42 at main c80f141dd0cf6890791c882d09513c11f6541139 (23/23 passed in 351s (-j4))
- This baseline: 2026-12-06 15:33:00 at main 2ea547332dac54047119e63a9dbf8d258a6d05a6 (21/23 passed in 602s (-j4), reruns 648s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Findings (2026-12-06, worker): not a code regression, machine load (third time, same as -1 and -2)
- No change between the passing (c80f141d) and failing (2ea54733) baselines touches DS2 game output.
  `git diff --stat c80f141d 2ea54733 -- . ':!.okf'` has 5 files. `tools/spells.py` changes only comments, the
  `ds2_duration` helper and the selftest (no table value changed). The other 4 are `tools/blender/render_sprites.py`
  (offline), `tools/okf_tasks.py` and `tools/session.py` (workflow), and the pilot `sprite3d_thrikreen.json`.
  `gemrb-build/ship-install` binaries are unchanged since 2026-12-05 22:50, before the passing baseline.
- Same signature as before: the `do LeaveAreaLUA("D2RG44",...)` event comes at about 8 s, then nothing until the
  timeout. The run.log stops inside D2RG44's `Loading actors`, at `DS429.bcs`.
- Each scenario run alone in this worktree (main ec11d1d9 Stage A), with 11-13 other `gemrb.exe` from other
  workers running: `ds2_death_give` FAIL 0/0 282 s (`no done event (crash? exit code 1)`); `ds2_journal_end` FAIL
  8/8 393 s, `end: timeout` (its timeout is 360 s). Earlier on main, `ds2_death_give` passed 6/6 in 178 s and 198 s
  (runs 20261206-135720 and -144609), with fewer instances running.
- No bisect: there is no game change to bisect. The cause is already the open task
  [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). No new task.

## Answer (user, 2026-12-07)
Leave it open until the cause is known; see [baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md). Waits on [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), then a suite run on main decides.

## Open question for the user (answered above)
This is the same question as -1 and -2. "Done when" needs `--all --ds2` on main to pass, and this machine cannot show
that under worker load until ds2-d2rg44-load-hang lands. Close -1, -2 and -3 as machine load? Or pause mainbuild's
DS2 baseline-regression filing until that task lands? Every DS2 baseline taken under load files another copy of this
task.
