---
type: task
title: 'session.py finish: refuse a merge without a passing suite receipt'
description: 'finish merges whatever the worker committed; make it require a harness receipt that matches the branch, for each game the diff touches.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/session.py, tools/harness.py, tools/mainbuild.py, AGENTS.md]
tags: [workflow, testing, audit]
verify_none: workflow tooling; proven by `tools/receipt.py --selftest` and a real `harness.py --all` receipt
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# session.py finish: refuse a merge without a passing suite receipt

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- `session.py finish` runs no tests and reads no result: "done" is the worker's own closing lines. 27 of 118 done worker runs that touched the translator, build or GUIScripts never ran `harness.py --all` (11 ran no scenario), and `ds2_death_give` was merged failing on a full build.
- Chosen design (user asked which, 2026-12-04): a mechanical receipt checked by `finish`, not the author judging its own doneness (that is what we have now). The judgement half is [task-verifier](/tasks/task-verifier.md).

## Approach
1. `harness.py --all` (and `--all --ds2`) writes a receipt in the worktree's `build/`: game, pass/fail per scenario, flaky list, and a key made like `mainbuild.baseline_key()` (hash of the build inputs, `tests/`, `gemrb/GUIScripts`), so a later commit that only edits `.okf/` keeps it valid.
2. `finish` computes which games the branch's diff touches (`buildstamp.touched_inputs`, plus `tests/scenarios` by their `game`). Docs/tasks-only diff: no receipt needed. Otherwise it needs a receipt per touched game whose key matches the branch, and exits non-zero with the exact command to run when one is missing or stale.
3. A failing scenario is accepted only if it also fails in main's current baseline; a scenario that passed only on rerun is printed and written to `work/flaky.log` (date, slug, scenario).
4. New task field `verify: [scenario, ...]`: the scenarios that prove the task. `finish` requires each to exist and pass in the receipt. A code task with an empty `verify` needs a line `verify_none: <reason>` in the task file.
5. After a merge, when main's baseline loses a scenario that passed before, mainbuild files a P1 task naming the merged slug.
6. `--force "<reason>"` for the user only; workers.py's prompt forbids it. Update AGENTS.md's Tests must and the session loop.

## Done when
- A branch that changes `tools/translate/` with no receipt, a stale receipt, or a failing non-baseline scenario is refused by `finish`; a docs-only branch still merges. Shown by a self-test (`session.py --selftest` or a script under `tests/`) that builds throwaway branches, not by hand.
