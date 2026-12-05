---
type: task
title: 'Push and open the PR: CacheScript stops at a block without a condition or response set'
description: 'The user pushes pr-bcs-null-response-set and opens the issue and PR prepared by upstream-bcs-null-response-set; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-bcs-null-response-set.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Push and open the PR: CacheScript stops at a block without a condition or response set

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md) prepares the commit and texts.

## Goal
The PR for `pr-bcs-null-response-set` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Push `pr-bcs-null-response-set` (one commit `2fdff3da0` on upstream/master, not stacked) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-bcs-null-response-set.md`, then the PR from `pr-bcs-null-response-set.md` with `Fixes #<issue>`. Independent of the trigger ID PR ([upstream-bcs-trigger-id-bounds-submit](/tasks/upstream-bcs-trigger-id-bounds-submit.md)); either can go first.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-04)
Submitted with the batch script (`D:\Downloads\gemrb\pr-text\batch-2026-12-04\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2619, PR https://github.com/gemrb/gemrb/pull/2620. Checked on GitHub: the PR head is the local `pr-bcs-null-response-set` commit `2fdff3da0`, the PR body starts with `Fixes #2619`, the issue ends with `A fix is ready: PR #2620.`; bodies are the drafts. No open upstream issue or PR covered the same fix (searched before submitting). Links recorded in [GemRB reference](/reference/gemrb-reference.md).
