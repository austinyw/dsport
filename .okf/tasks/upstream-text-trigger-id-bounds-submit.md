---
type: task
title: 'Push and open the PR: GenerateTrigger rejects trigger.ids entries with a too high ID'
description: 'The user pushes pr-text-trigger-id-bounds and opens the issue and PR prepared by upstream-text-trigger-id-bounds; a short session records the links.'
status: draft
task_state: needs-user
priority: 4
size: XS
depends_on: [/tasks/upstream-text-trigger-id-bounds.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---
# Push and open the PR: GenerateTrigger rejects too high trigger.ids entries

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-trigger-id-bounds](/tasks/upstream-text-trigger-id-bounds.md) prepares the commit and texts.

## Goal
The PR for `pr-text-trigger-id-bounds` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Push `pr-text-trigger-id-bounds` (one commit on upstream/master, not stacked) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-text-trigger-id-bounds.md` (replace `#<bcs issue>` with the issue of [upstream-bcs-trigger-id-bounds-submit](/tasks/upstream-bcs-trigger-id-bounds-submit.md), or drop that sentence if it is not open yet), then the PR from `pr-text-trigger-id-bounds.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
