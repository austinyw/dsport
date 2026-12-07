---
type: task
title: 'DS2 baseline regression: ds2_allegiance, ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 3 scenario(s) that passed before; merged since: pdf-index-root-folder, upstream-savegame-args-fix, arena-stage2-until-flaky, ds2-journal-end-temple-quest, read-first-pitfalls-usage, receipt-new-module-scope.'
status: draft
task_state: done
priority: 1
size: S
depends_on: [/tasks/ds2-temple-creature-script-size.md, /tasks/ds2-d2rg44-load-hang.md]
touches: []
tags: [testing, regression, baseline, needs-quiet]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T08:26:53Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

**Result (2026-12-07):** closed, the cause is known and fixed: not a code regression but the D2RG44/start-area script loading under load, fixed by [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and ship's buffered BCS read (#2588), measured in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). Main's post-merge DS2 baseline (2026-12-07 13:56, main c208bcee, game d467e2a3): 28/28 in 177 s at -j4, no reruns; `ds2_allegiance` 20 s, `ds2_death_give` 19 s, `ds2_journal_end` 79 s. At the 16-slot cap (3 DS2 suite runs at -j16, `--retry 0`) all three passed every run in 20-86 s.

## Context
- Lost scenarios: `ds2_allegiance`, `ds2_death_give`, `ds2_journal_end`
- Merged since the previous baseline: pdf-index-root-folder, upstream-savegame-args-fix, arena-stage2-until-flaky, ds2-journal-end-temple-quest, read-first-pitfalls-usage, receipt-new-module-scope
- Previous baseline: 2026-12-06 01:40:52 at main d36d9298f519e3d9659280e20a5d7628954ae86f (20/20 passed in 311s (-j4))
- This baseline: 2026-12-06 03:26:53 at main 349ba0d468779ff9b9edf5f46e764230f6f7fee9 (17/20 passed in 617s (-j4), reruns 800s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Findings (2026-12-06, worker): not a code regression, machine load
- **No game change between the baselines.** `git diff --stat d36d9298 349ba0d4` outside `.okf/` touches only
  `tests/repro/savegame_args.json`, `tests/scenarios/arena_opening.json`, `tools/buildstamp.py`,
  `tools/receipt.py` (suite-receipt module scoping, receipt-new-module-scope) and `tools/pdf_index.py`. None of
  these feeds the DS2 build or the in-game driver. `ship-install` was last rebuilt 2026-12-05 22:50, before the
  passing 01:40 baseline.
- **The same code passes and fails within minutes.** Other worktrees on the same main ran `ds2_allegiance` between
  03:20 and 03:31: 5 PASS (34-44 s, ready at ~16 s), then FAIL again at 03:31. The failing baseline took 617 s plus
  800 s of reruns, against 311 s for the previous one.
- **Every failure is a timeout, not a wrong expect.** My reruns alone in this worktree, with 9-15 other GemRB
  instances running (the machine-wide cap is 16, `paths.GEMRB_SLOTS`):
  - `ds2_allegiance`: 77 s, timeout before `ready`; then 64 s, `ready` at 52.9 s (16.4 s on a quiet run), all
    5 expects it reached passed, and the scenario's 60 s timeout (counted from start, load included) ran out.
  - `ds2_death_give`: `ready` at 6.9 s, then the `LeaveAreaLUA` to D2RG44 never finished in 282 s (pitfall: the
    temple's 27-60 MB creature scripts).
  - `ds2_journal_end`: 8/8 expects, then no done event at 402 s, also on the D2RG44 trip.
- A background wait for a quiet machine (at most 3 GemRB instances) polled for 40 min and never saw fewer than 10.
- The 16-slot cap was calibrated on the DS1 suite only (`.okf/testing/harness-instance-cap.md`). DS2 area loads
  are much heavier, so under a full cap they run past these scenarios' timeouts.

## Answer (user, 2026-12-07)
"no, leave it open until its known. closing would be premature." Not closed as load. It now waits on the two fixes for the likely cause, [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md); once both are done, a session runs `harness.py --all --ds2` on main (and these three alone) and closes this only if they pass, else digs into the real regression.

## Open question for the user (answered above)
"Done when" needs `harness.py --ds2 --all` on main to pass these three, and only a quieter machine can show that.
Please run on a quiet machine (no workers), from main:
`.venv/Scripts/python.exe tools/harness.py --all --ds2` (or just the three names). I expect a pass, which would
mean the baseline failure was load and this task can close. If one still fails with few other GemRB instances
running, it is a real regression: reopen this task with that run's report.
Follow-up for the cause (load time counted against the scenario timeout, and a DS1-only cap):
[ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md) (harness-ds2-load-timeout was merged into it, 2026-12-06).
