---
type: task
title: 'Push and open the PR: GenerateTrigger rejects trigger strings without "("'
description: 'The user pushes pr-text-trigger-negate-no-paren and opens the issue and PR prepared by upstream-text-trigger-negate-no-paren; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-text-trigger-negate-no-paren.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---
# Push and open the PR: GenerateTrigger rejects trigger strings without "("

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md) prepares the commit and texts.

## Goal
The PR for `pr-text-trigger-negate-no-paren` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Push `pr-text-trigger-negate-no-paren` (one commit on upstream/master a6e366082, not stacked) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-text-trigger-negate-no-paren.md`, then the PR from `pr-text-trigger-negate-no-paren.md` with `Fixes #<issue>`. It touches the same function as [upstream-text-trigger-id-bounds-submit](/tasks/upstream-text-trigger-id-bounds-submit.md) (a few lines apart, no textual conflict expected); both can be open at once.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-03)
Issue https://github.com/gemrb/gemrb/issues/2605 and PR https://github.com/gemrb/gemrb/pull/2606 opened by the user. Both bodies match the drafts (`Fixes #2605`); the PR head is `fafdfe46c`, the same as the local commit and the fork's branch. Actions and AppVeyor were running. Step 0 ran after the push: `gh search` for GenerateTrigger / GenerateAction / find_first_of in gemrb/gemrb finds only our own #2603-#2606, no duplicate. Links recorded in [GemRB reference](/reference/gemrb-reference.md).