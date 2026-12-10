---
type: task
title: 'Verify a worker run merges with a --gate receipt and no full-suite run'
description: 'Post-merge check for suite-gate-targeted: confirm a real game-touching worker run finishes with --gate receipts (no --all on the branch) and record its summary.log line and gate wall time.'
status: draft
task_state: done
parent: suite-gate-targeted
priority: 4
size: S
depends_on: [/tasks/suite-gate-targeted.md]
touches: [.okf/tasks/suite-gate-targeted-worker-check.md]
tags: [workflow, harness, testing]
generated:
  by: antigravity/gemini
  at: 2026-12-07T09:44:00Z
---

# Verify a worker run merges with a --gate receipt

## Goal
Confirm the second half of [suite-gate-targeted](/tasks/suite-gate-targeted.md)'s post-merge expectation once `--gate` is live on `main`: inspect `work/worker-logs/summary.log` after a worker finishes a game-touching task and verify it used `harness.py --gate <slug>` (no `--all` run on the branch) and merged cleanly.

## Done when
- One real game-touching worker run merges with a `--gate` receipt and no full-suite run on the branch; its `summary.log` line and the gate's wall time are recorded in this task's result.

## Result
- 2026-12-10: [library-runner-death-crash](/tasks/library-runner-death-crash.md) (worker w4) changed `tests/scenarios/range_mirror.json`, `tools/lib_ticks.py` and `tools/lib_ticks/logic_runner.cpp`. It merged as `82a3be8c` on a `--gate` receipt. The branch never ran the full suite: in both worker logs (`w4-20261210-001632.jsonl` and `-002203-verify.jsonl`) the only harness command is `harness.py --gate library-runner-death-crash`. Every `--all` hit is quoted doc text, and the 169/170 and 33/33 lines are main's 2026-12-09 baselines that `session.py start` printed.
- Gate: `17/17 passed in 72s (-j4, 4 lib)`, about 9% of the 800 s a full DS1 `--all` takes.
- `summary.log` lines:
  - `2026-12-10 00:22:03 w4 DONE 5.5 min, 53 turns, $1.28: slug: library-runner-death-crash | outcome: done | why: ... gate 17/17.`.
  - `2026-12-10 00:22:49 w4 VERIFIED library-runner-death-crash 0.7 min, 8 turns, $0.33: merged`.
