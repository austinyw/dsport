---
type: task
title: 'Gate every game a branch touches: say which receipts finish will want, and build the missing game'
description: 'Three of four finish refusals on 2026-12-10 were receipt-missing: the branch changed tools/ (so finish wants DS1 and DS2 receipts) but the worker built and gated one game only, and the workers.py retry cannot pass because the other game is not built in the worktree.'
status: draft
task_state: done
verify_none: 'workflow tools only (session.py, workers.py, docs): no game receipt needed; proven by workers.py --selftest and a live retry on a stuck worktree (Result)'
priority: 3
size: S
depends_on: []
touches: [tools/workers.py, tools/session.py, AGENTS.md, .okf/project/task-workflow.md, .okf/project/working-rules.md]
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
1. `session.py gate [<slug>]` (run in the worktree): compute `receipt.touched_games(main, HEAD)` and run `harness.py --gate <slug> [--ds2]` for each of them in turn (building a game first only if `--build` is given, else stop with the exact build command). Kept out of `harness.py` (held by harness-prove-driver-changes, 2026-12-10).
2. `session.py start` / the worker prompt: say the rule once: "a change outside tests/scenarios gates both games; build each game you gate".
3. `workers.py handle_finish_refusal`: for `receipt-missing <game>` when the worktree has no build of that game, run that game's build (`build_game.py ab` / `build_ds2.py ab`) before the `--gate` retry, so the retry can pass.
4. `--selftest`s for the touched-games listing and the build-then-gate retry.
5. Unstick the three worktrees above (resume: build the other game, gate it, finish).

## Done when
A branch touching `tools/` gated with plain `--gate <slug>` gets both receipts, and a worker run that gated one game only is merged by the retry instead of being refused.

## Result (2026-12-10)
- `session.py gate [SLUG] [--build]` (run in the worktree): `gate_plan` = `receipt.touched_games(main, HEAD)`; runs `harness.py --gate SLUG [--ds2]` for each; a missing or stale game (`buildstamp.stale`) is built first with `--build`, else its build command is printed (exit 2). Checked on the four refused branches: `gate_plan` gives `[ds1, ds2]` for each (baseline-regression-2026-12-09-1, ds2-aravinda-spell-slots, harness-prove-driver-changes, gap-cond-bitsnoop).
- `workers.py`: `_default_run_gate` (the finish-refusal retry) reads harness.py's `STALE BUILD ... rebuild: tools/<script> <stage>` line (`stale_rebuild`), builds that game in the worktree, and gates again. `FINISH_RULE` tells workers to run `session.py gate <slug> --build` (every game, even for a "DS2 task").
- Docs: AGENTS.md (Tests), working-rules.md, task-workflow.md (Verifier retry).
- `workers.py --selftest`: parse of both stale forms, build-then-gate, failed build, plain gate failure: ok. `session.py --selftest` ok.
- Live: the retry on `baseline-regression-2026-12-09-1` (DS1 built only, refused `receipt-missing ds2`) built DS2 (`build_ds2.py ab`), gated it 12/12 and wrote `receipt-ds2.json`, 6.9 min. That worktree now has both receipts; its task file says `open` (set by the earlier refusal), so a resume or the user finishes it. Step 5 for the other two (ds2-aravinda-spell-slots, harness-prove-driver-changes) is left to their resume, which now runs `session.py gate --build`.
