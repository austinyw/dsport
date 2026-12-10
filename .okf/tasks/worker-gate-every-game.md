---
type: task
title: 'Gate every game a branch touches: say which receipts finish will want, and build the missing game'
description: 'Three of four finish refusals on 2026-12-10 were receipt-missing: the branch changed tools/ (so finish wants DS1 and DS2 receipts) but the worker built and gated one game only, and the workers.py retry cannot pass because the other game is not built in the worktree.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, tools/workers.py, tools/session.py]
tags: [workers, harness-infra]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:30:00Z
---

# Gate every game a branch touches

**Opened (user, 2026-12-10)**, next to [worker-done-state-precheck](/tasks/worker-done-state-precheck.md).

## What happened (worker summary.log, 2026-12-10 00:12-00:19)
- `baseline-regression-2026-12-09-1` (changed `tools/build_game.py`, `README.md`): built and gated DS1 only; finish: `REFUSED receipt-missing ds2`; the workers.py `--gate ... --ds2` retry failed (the worktree has no `build/ds2`, so `check_build` stops it).
- `ds2-aravinda-spell-slots` (changed `tools/actors.py`, `tools/creature_spells.py`, a DS2 scenario): built and gated DS2 only; finish: no DS1 receipt.
- `harness-prove-driver-changes`: gated DS1 only; finish: no DS2 receipt.
- Rule (`receipt.touched_games`): a scenario file asks for its own game, **any other in-scope path asks for every game**. Workers pick the game from the task's subject ("DS2 task" -> `--ds2`), and the worker prompt (`FINISH_RULE`: "`harness.py --gate <slug> [--ds2]`") reads as one or the other.

## Do
1. `harness.py --gate <slug>` without a game flag: compute `receipt.touched_games(main, HEAD)` and gate each of them in turn (building a game first only if `--build` is given, else stop with the exact build command); with `--ds2`/`--ds1` it gates just that game, as now, but ends with `receipts still needed: <games>` when others are touched.
2. `session.py start` / the worker prompt: say the rule once: "a change outside tests/scenarios gates both games; build each game you gate".
3. `workers.py handle_finish_refusal`: for `receipt-missing <game>` when the worktree has no build of that game, run that game's build (`build_game.py ab` / `build_ds2.py ab`) before the `--gate` retry, so the retry can pass.
4. `--selftest`s for the touched-games listing and the build-then-gate retry.
5. Unstick the three worktrees above (resume: build the other game, gate it, finish).

## Done when
A branch touching `tools/` gated with plain `--gate <slug>` gets both receipts, and a worker run that gated one game only is merged by the retry instead of being refused.
