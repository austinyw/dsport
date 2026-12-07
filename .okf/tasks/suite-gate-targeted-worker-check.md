---
type: task
title: 'Verify a worker run merges with a --gate receipt and no full-suite run'
description: 'Post-merge check for suite-gate-targeted: confirm a real game-touching worker run finishes with --gate receipts (no --all on the branch) and record its summary.log line and gate wall time.'
status: draft
task_state: open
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
