---
type: task
title: 'Push and open the PR: text object and string parameters stop at the end of the string'
description: 'The user pushes pr-text-param-blind-skips and opens the issue and PR prepared by upstream-text-param-blind-skips; a short session records the links.'
status: draft
task_state: rejected
priority: 4
size: XS
depends_on: [/tasks/upstream-text-param-blind-skips.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: text object and string parameters stop at the end of the string

## Goal
Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) prepared the two commits and the texts.

## Done when
The PR for `pr-text-param-blind-skips` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps (user)
1. Push `pr-text-param-blind-skips` (two commits on upstream/master 722720dd5, not stacked on pr-text-action-param-overrun; same file, different lines, so either merges first) to `origin` (austinyw/gemrb).
2. In `D:\Downloads\gemrb\pr-text\issue-text-param-blind-skips.md`, replace `#<issue of the overrun PR>` with the issue number of [upstream-text-action-param-overrun-submit](/tasks/upstream-text-action-param-overrun-submit.md) (or drop that sentence if it is not open yet). Open the issue, then the PR from `pr-text-param-blind-skips.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Steps (session)
Check both against the drafts and the pushed commits (`git ls-remote origin pr-text-param-blind-skips`), record the links in [GemRB reference](/reference/gemrb-reference.md), set `done`.

Reopened (user, 2026-12-05): waits for [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) to be verified for real again before the push.

## Closed (user, 2026-12-10)
Rejected with [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md): not verifiable on a stock setup, outside port scope. Branch stays unpushed.
