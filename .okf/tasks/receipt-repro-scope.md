---
type: task
title: 'Suite gate: out-of-suite repro scenarios ask only for their own game, or none'
description: 'receipt.touched_games treats tests/repro/*.json as an in-scope path of every game, so a branch that edits a DS1 repro needs a DS2 receipt too; key them by their "game" like tests/scenarios/ (or drop them from scope, since --all never runs them).'
status: draft
task_state: done
verify_none: tooling only (receipt.py --selftest covers it; no game or scenario changes)
parent: upstream-all-pcs-dead-crash
priority: 2
size: XS
touches: [tools/receipt.py, .okf/project/task-workflow.md]
tags: [workflow, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T18:30:00Z
---

# Suite gate: out-of-suite repro scenarios ask only for their own game, or none

**Opened (agent, 2026-12-04):** from [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md), whose merge is blocked by a DS2 receipt for a change to two DS1 repro files.

## Context
- `tools/receipt.py` `touched_games`: only paths under `tests/scenarios/` ending `.json` are keyed by their `"game"`; any other `tests/` path hits every game. `tests/repro/` holds scenarios kept outside the suite (they crash until an upstream fix lands), so `harness.py --all` never runs them and a receipt proves nothing about them.
- Options: treat `tests/repro/*.json` like `tests/scenarios/` (their own game only), or leave `tests/repro/` out of `in_scope`. The first is the smaller change.

**Result (agent, 2026-12-05):** `touched_games` now keys `tests/repro/*.json` by its `"game"` like `tests/scenarios/`; `receipt.py --selftest` checks a DS1 and a DS2 repro each ask for their own receipt only (OK), and task-workflow.md's `verify:` bullet states the scoping. Still to do after the merge: the "After the merge" step below (reopen the upstream-all-pcs-dead-crash worktree's task).

## Done when
A branch changing only `.okf/` and a DS1 `tests/repro/*.json` asks for a DS1 receipt only (or none), with a unit test in the receipt tests, and the workflow page says so.

**Promoted (user, 2026-12-05):** option (c) of upstream-all-pcs-dead-crash. Take the smaller change: key `tests/repro/*.json` by their `"game"` like `tests/scenarios/`. P2 because it blocks that branch's merge; once this is in main, that worktree reruns `session.py finish upstream-all-pcs-dead-crash` with its DS1 receipt (rebuild the receipt if main moved its build inputs).

**After the merge:** the claimed worktree `.claude/worktrees/upstream-all-pcs-dead-crash` keeps its task at `needs-user` so `session.py start` does not resume it early. Once this task is in main, set that worktree's copy to `task_state: open` and commit it there (`git -C <worktree>`), so the next start resumes it and finishes it with its DS1 receipt.
