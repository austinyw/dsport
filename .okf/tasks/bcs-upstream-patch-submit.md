---
type: task
title: 'Buffered BCS read: review and hand over the upstream PR'
description: 'After the user answers bcs-upstream-patch: run the owed /code-review max on pr-bcs-upstream-patch, fix findings, and hand the branch and PR text over; record the PR link.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/bcs-upstream-patch.md]
touches: [gemrb-wt/pr-bcs-upstream-patch, tools/tracy/buffered-bcs.patch, .okf/reference/gemrb-reference.md]
tags: [performance, gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:30:00Z
---

# Buffered BCS read: review and hand over the upstream PR

## Goal
The `CacheScript` memory-buffer commit is reviewed, pushed by the user and open as a PR on github.com/gemrb/gemrb.

## Context
- Commit `75ffdbe86` on `pr-bcs-upstream-patch`, backport `b01734ee5` on `test-bcs-upstream-patch`, PR text draft and own one-pass review: [bcs-upstream-patch](/tasks/bcs-upstream-patch.md).
- Conventions: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). The `/code-review max` needs an interactive (non-worker) session.

## Approach
1. Rebase on current `upstream/master` if it moved; rebuild (`tools/gemrb_build.py`).
2. `/code-review max` on the branch; fix findings (e.g. check the `Read` return value), amend, keep it signed; regenerate `tools/tracy/buffered-bcs.patch`.
3. `needs-user`: the user pushes and opens the PR. Record the link in [GemRB reference](/reference/gemrb-reference.md).

## Done when
The PR link is recorded in GemRB reference.
