---
type: task
title: 'Seed only the game and build stage a task needs, on first build request.'
description: 'Seed only the game and build stage a task needs, on first build request.'
status: draft
task_state: open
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
- Checks: `stageseed.py --selftest` 10 ok; `session.py --selftest` exit 0. `buildstamp.py --selftest` has 3 FAILs that main has too (follow-up buildstamp-selftest-ds2-deps).
- Docs: AGENTS.md, task-workflow.md, working-rules.md, pitfalls.md (DS2 re-seed fix is now `build_ds2.py b`).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: after --gate retry, finish refused: REFUSED receipt-stale ds1 worktree-lazy-seeding: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-17 21:03:56 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-lazy-seeding` in the worktree (after its build), commit, then finish again
