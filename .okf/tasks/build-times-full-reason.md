---
type: task
title: 'Record why a Stage A build was full in build-times.jsonl'
description: 'Add a reason field (gate, explicit --full, no scenario of that game in verify, main, partial refused) to each Stage A row of work/build-times.jsonl and a --by-reason view to build_times.py, so usage can be measured without matching gate logs and transcripts.'
status: draft
task_state: proposed
parent: partial-stage-a-usage-measure
priority: 3
size: S
depends_on: []
touches: []
tags: [build, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T06:45:00Z
---

**Found by** [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md) (2026-12-19).

## Why
Splitting full Stage A runs into gate vs iteration and finding why an iteration build went full took matching `work/worker-logs/w*-gate.log` windows and grepping transcripts. A recorded reason makes the next measurement one command.

## Do
- In the Stage A timing row, write `reason`: `gate`, `full-flag`, `no-verify-scenario`, `main`, or `partial` (with the regions).
- `tools/build_times.py --stage A --by-reason` prints count and hours per reason.
