---
type: task
title: 'Document the local GemRB repo at ..\gemrb'
description: 'Note in project/agent docs that the local GemRB git repo lives at ..\gemrb, where we can inspect upstream code when needed and stage commits to turn into MRs.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [AGENTS.md, .okf/reference/gemrb-reference.md, .okf/project/working-rules.md]
tags: [docs, gemrb, upstream, workflow]
generated:
  by: antigravity
  at: 2026-11-29T14:46:00Z
---

# Document the local GemRB repo at `..\gemrb`

## Goal
Record in the repo's agent instructions and OKF reference docs that a local GemRB git repository is located at `..\gemrb` (relative to `dsport/`), where sessions can read upstream GemRB code if necessary and stage commits on branches to turn into upstream MRs.

**Result:** Documented `..\gemrb` (and its distinction from read-only `ref/gemrb-src`) in `AGENTS.md`, `.okf/reference/gemrb-reference.md`, and `.okf/project/working-rules.md`.

## Context
- `AGENTS.md` currently notes that GemRB is not ours and never to modify the shipped engine or `ref/gemrb-src`, and that an engine change becomes an upstream PR or custom build.
- `.okf/reference/gemrb-reference.md` and `.okf/project/working-rules.md` point to `ref/gemrb-src` (source matching our shipped 0.9.5 binary `b33f0e7`).

## Approach
1. Update `AGENTS.md` (Ownership section) to note `..\gemrb` as the local GemRB git checkout for reading upstream code and staging commits for upstream MRs, while keeping the shipped binary and `ref/gemrb-src` read-only.
2. Update `.okf/reference/gemrb-reference.md` and `.okf/project/working-rules.md` to explain the distinction between `ref/gemrb-src` (matches the shipped 0.9.5 binary) and `..\gemrb` (upstream GemRB git repo for reference and staging MR commits).

## Done when
`AGENTS.md`, `.okf/reference/gemrb-reference.md`, and `.okf/project/working-rules.md` clearly document `..\gemrb` and its role for upstream code reference and staging MR commits.

## Depends on
- Nothing: this task can start now.
