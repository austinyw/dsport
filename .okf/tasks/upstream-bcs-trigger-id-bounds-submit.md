---
type: task
title: 'Push and open the PR: ReadTrigger keeps triggers with a too high ID'
description: 'The user pushes pr-bcs-trigger-id-bounds and opens the issue and PR prepared by upstream-bcs-trigger-id-bounds; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-bcs-trigger-id-bounds.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# Push and open the PR: ReadTrigger keeps triggers with a too high ID

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md) prepares the commit and texts.

## Goal
The PR for `pr-bcs-trigger-id-bounds` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Push `pr-bcs-trigger-id-bounds` (one commit on upstream/master, not stacked) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-bcs-trigger-id-bounds.md`, then the PR from `pr-bcs-trigger-id-bounds.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-03)
Issue https://github.com/gemrb/gemrb/issues/2607 and PR https://github.com/gemrb/gemrb/pull/2608 opened by the user. Both bodies match the drafts (`Fixes #2607`); the PR head is `3ac1e77d3`, the same as the local commit and the fork's branch. Step 0 (duplicate search: MAX_TRIGGERS, ReadTrigger, triggerflags, too high trigger) found nothing related. The text counterpart is #2609 / #2610. Links recorded in [GemRB reference](/reference/gemrb-reference.md).
