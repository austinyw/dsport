---
type: task
title: 'Seed only the game and build stage a task needs, on first build request.'
description: 'Seed only the game and build stage a task needs, on first build request.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/stageseed.py, tools/buildstamp.py, tools/build_game.py, tools/build_ds2.py, tools/buildlock.py, AGENTS.md, .okf/project/task-workflow.md, .okf/project/working-rules.md, .okf/project/pitfalls.md]
verify_none: worktree tooling, no game behaviour changes; proved by tools/stageseed.py --selftest (seeds on first need, never overwrites, failed or raced copy, stale() hook) and session.py --selftest
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Seed only the game and build stage a task needs, on first build request.

## Result
- `session.py start` no longer copies main's Stage A of both games into every worktree; it prints one `SEED on first build` line.
- New `tools/stageseed.py` (seed_work moved out of session.py, plus `ensure_seeded`): seeds one game's `work/<game>/src` from main's on first need. Hooks: `buildstamp.stale()` (so harness.py and `session.py gate --build` see a `b`, not `ab`), and `build_game.py` / `build_ds2.py` for stages without `a`. The copy goes to `src.seed-<pid>` and is renamed in last, so a concurrent check never sees half a src; a raced or failed copy leaves the other copy or nothing.
- Kept out of session.py on purpose: importing session from buildstamp made 13 tools (session, okf_tasks, receipt, kb, ...) DS1/DS2 build inputs; now only `tools/stageseed.py` is added (`buildstamp.build_modules()` diff against HEAD).
- Checks: `stageseed.py --selftest` 10 ok; `session.py --selftest` exit 0. `buildstamp.py --selftest` prints `buildstamp selftest: OK` (its 3 earlier FAILs were fixed on main by diskspace-not-build-input, merged here). Players notice nothing: this only changes worktree tooling, and seeding copies the same Stage A output as before.
- Docs: AGENTS.md, task-workflow.md, working-rules.md, pitfalls.md (DS2 re-seed fix is now `build_ds2.py b`).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: after --gate retry, finish refused: REFUSED receipt-stale ds1 worktree-lazy-seeding: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-17 21:03:56 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-lazy-seeding` in the worktree (after its build), commit, then finish again

## Verifier

### Verifier fail 1 (2026-12-18)

Reasons: The lazy-seeding work itself is verified: the stageseed and session selftests pass, and a real seed from main's Stage A copies once and never overwrites. The problem is the follow-up task this branch files, .okf/tasks/buildstamp-selftest-ds2-deps.md, and its entry in index.md. It describes 3 buildstamp.py --selftest failures that main's commit 1403de66 (diskspace-not-build-input) has already fixed, and that commit is merged into this branch: `buildstamp.py --selftest` in this worktree now prints 'buildstamp selftest: OK'. Merging it would put an already-fixed task on the board for a worker to claim. Remove that task file and its index line, or close it as superseded by diskspace-not-build-input. Then update the Result line that says "buildstamp.py --selftest has 3 FAILs that main has too" so it says the selftest now passes.

- check-done-when: pass - `stageseed.py --selftest` gave 10 ok, exit 0, and `session.py --selftest` exited 0; a real ensure_seeded run against main's DS2 Stage A (with the fork diff stubbed as empty, as for a fresh worktree) printed 'SEEDED work/ds2/src ... 6 s' and left [buildstamp-a.json, seed.json, src], a second call returned '' (no re-copy), and the diff shows start now prints only the 'SEED on first build' line.
- check-scenarios: n/a - `git diff main...HEAD --stat` touches nothing under tests/scenarios/.
- check-behavior: n/a - The diff only changes worktree and build tooling (session.py, stageseed.py, buildstamp.stale hook, and the b-stage entry of build_game.py and build_ds2.py) plus docs, and it seeds the same Stage A output as before, so players see no difference in the game.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, and receipt.py --loosened found nothing.
- check-todo-delta: n/a - This is not a translator task: it touches no tools/ds1_*/ds2_* translation or script patches.
- check-followups: fail - The filed follow-up buildstamp-selftest-ds2-deps is about 3 buildstamp selftest FAILs (build_ds2.py and ds2music.py counted as DS1 inputs). Main's 1403de66 (diskspace-not-build-input), already merged into this branch, fixed them: my run of `buildstamp.py --selftest` in this worktree prints 'buildstamp selftest: OK' with no FAIL lines, so the task is obsolete.
