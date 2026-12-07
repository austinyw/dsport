---
type: task
title: 'Finish gate: targeted scenarios and a smoke set before the merge, the full suite once on main'
description: 'Replace the full-suite receipt in session.py finish with the task''s verify scenarios, --prove for new ones and a fixed smoke set. The full suite runs once, in main''s baseline after the merge, which already files a regression task.'
status: draft
task_state: done
verify_none: 'tooling/workflow change proven by receipt.py --selftest (32/32 OK), mainbuild.py --selftest (ok), DS1 --gate (14/14 in 75s) and DS2 --gate (12/12 in 64s)'
priority: 1
size: L
depends_on: [/tasks/suite-flaky-quarantine.md]
touches: [tools/receipt.py, tools/session.py, tools/harness.py, tools/workers.py, tests/smoke.json, AGENTS.md, .okf/project/task-workflow.md, .okf/project/working-rules.md]
tags: [workflow, harness, testing]
reads: [.okf/tasks/suite-gate-slimdown-plan.md, .okf/tasks/finish-suite-gate.md]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-07T02:50:00Z
---

# Finish gate: targeted scenarios before the merge, the full suite once on main

## Goal
A game-touching task merges after minutes of testing, not after 20-40 minutes of both full suites, and a branch that fell behind main is not sent back to merge, rebuild and rerun everything (user decision, 2026-12-06).

## Context
- Numbers: [suite-gate-slimdown-plan](/tasks/suite-gate-slimdown-plan.md). Today's gate: [finish-suite-gate](/tasks/finish-suite-gate.md), `receipt.check`, and the "Musts" in AGENTS.md.
- Main's baseline (`mainbuild.run_baseline`) already runs both suites after each game-changing merge and files `baseline-regression-<date>-<n>` naming the merges since the last good one. That becomes the one full regression check.
- The accepted cost (user, 2026-12-06): a regression can sit on main until the next baseline finds it, and coalesced merges may need a bisect across a few commits.

## Approach (a suggestion)
- `tests/smoke.json`: 10-15 scenarios per game covering start, an area load, a talk, a click, combat, a store, save/load. Pick ones with no entry in `work/flaky.log`.
- `harness.py --gate <slug> [--ds2]`: runs the smoke set, the task's `verify:` scenarios and every scenario file the branch adds or changes, and writes the receipt (same file, a `"scope": "gate"` field and the list it ran). `harness.py --all` stays for main's baseline and by-hand use.
- `receipt.check`: asks for the gate receipt; every scenario in it must pass (quarantined ones excepted, see the dependency). Keep: the receipt key (stale after a later game/test change on the branch), `verify:` / `verify_none:`, `--prove` for added scenarios.
- Drop: the comparison with main's baseline, the fork-point baseline history rule, and "this branch has not merged main: run `git merge main`, rebuild, rerun". After a clean `git merge` in `finish`, the result is what the baseline tests.
- `session.py start`: `BASELINE` lines stay as information (what fails on main now); "run the suite yourself first" goes.
- `workers.py` `FINISH_RULE` and the AGENTS.md / working-rules "All scenarios must pass before a commit" lines: say `--gate`.
- Baseline regression tasks: when the lost scenarios came with more than one merge, the task says how to bisect (`harness.py <scenario>` on each merge commit's build).

## Done when
- `receipt.py --selftest` covers the new rules: a gate receipt with all passing merges; a failing smoke or `verify:` scenario refuses; a branch behind main with a passing gate receipt merges.
- A worker run of a real game-touching task merges with a `--gate` receipt and no full-suite run on the branch; its summary.log line and the gate's wall time are in the result line.
- AGENTS.md, task-workflow.md and working-rules.md describe the new gate and nothing still tells a session to run `--all` before finishing.

## Result (2026-12-07)
- Added `tests/smoke.json` (14 zero-flake DS1 scenarios, 12 zero-flake DS2 scenarios; none in `work/flaky.log`).
- Updated `tools/receipt.py` (`load_smoke`, `changed_scenarios`, `gate_scenarios`, `gate_scenarios_worktree`, `write(..., scope, ran)`, and `check()` enforcing smoke + `verify:` + branch-changed scenarios while dropping baseline/fork/behind-main comparisons), `tools/harness.py` (`--gate [slug]`), `tools/session.py`, `tools/workers.py` (`FINISH_RULE`), `tools/mainbuild.py` (bisect steps when >1 merge landed before a regression), and `AGENTS.md`, `.okf/project/task-workflow.md`, `.okf/project/working-rules.md`.
- Verified: `receipt.py --selftest` (32/32 OK), `mainbuild.py --selftest` (ok), `harness.py --gate suite-gate-targeted` **14/14 in 75s (-j4)**, `harness.py --gate suite-gate-targeted --ds2` **12/12 in 64s (-j4)**.
- Filed post-merge follow-up: [suite-gate-targeted-worker-check](/tasks/suite-gate-targeted-worker-check.md) (to record the first live worker run's `summary.log` line once `--gate` is on `main`).
