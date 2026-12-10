---
type: task
title: 'Push and open the PR: Upstream PR: unregister only the given global hotkey callback'
description: 'The user pushes pr-hotkey-callback-identity and opens the issue and PR prepared by upstream-hotkey-callback-identity; a short session records the links.'
status: draft
task_state: proposed
parent: upstream-hotkey-unregister-all
priority: 6
size: XS
depends_on: [/tasks/upstream-hotkey-callback-identity.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Push and open the PR: Upstream PR: unregister only the given global hotkey callback

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-hotkey-callback-identity](/tasks/upstream-hotkey-callback-identity.md) prepares the commit and texts.

## Goal
The PR for `pr-hotkey-callback-identity` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-hotkey-callback-identity` onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-hotkey-callback-identity.md`, then the PR from `pr-hotkey-callback-identity.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
