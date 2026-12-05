---
type: task
title: 'Push and open the PR: Upstream PR: NextTriggerObject should set the Sender of the next trigger'
description: 'The user pushes pr-next-trigger-object and opens the issue and PR prepared by upstream-next-trigger-object; a short session records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-next-trigger-object.md, /tasks/upstream-next-trigger-object-ids.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: Upstream PR: NextTriggerObject should set the Sender of the next trigger

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) prepares the commit and texts.

## Goal
The PR for `pr-next-trigger-object` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-next-trigger-object` (two commits since 2026-12-03: the Sender fix, then [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md)) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-next-trigger-object.md`, then the PR from `pr-next-trigger-object.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-04)
Submitted with the batch script (`D:\Downloads\gemrb\pr-text\batch-2026-12-04\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2615, PR https://github.com/gemrb/gemrb/pull/2616. Checked on GitHub: the PR head is the local `pr-next-trigger-object` commit `662f59446`, the PR body starts with `Fixes #2615`, the issue ends with `A fix is ready: PR #2616.`; bodies are the drafts. No open upstream issue or PR covered the same fix (searched before submitting). Links recorded in [GemRB reference](/reference/gemrb-reference.md).
