---
type: task
title: 'Push and open the PR: Upstream: equipping a worn item with no animation code clears the shield overlay'
description: 'The user pushes pr-equip-item-shield and opens the issue and PR prepared by upstream-equip-item-clears-shield; a short session records the links.'
status: draft
task_state: done
parent: upstream-equip-item-clears-shield
priority: 3
size: XS
depends_on: [/tasks/upstream-equip-item-clears-shield.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Push and open the PR: Upstream: equipping a worn item with no animation code clears the shield overlay

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-equip-item-clears-shield](/tasks/upstream-equip-item-clears-shield.md) prepares the commit and texts.

## Result (2026-12-06)
Submitted by the user: issue https://github.com/gemrb/gemrb/issues/2638, PR https://github.com/gemrb/gemrb/pull/2639, **merged 2026-12-06** by lynx (merge `ba0b01c3a`), issue closed. PR head `31bd34e3e` = local `pr-equip-item-shield`; the issue ends with `A fix is ready: PR #2639.` Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-sync-1206](/tasks/upstream-pr-sync-1206.md)).

## Goal
The PR for `pr-equip-item-shield` (`D:\Downloads\gemrb\gemrb-wt\pr-equip-item-shield`, one commit on `upstream/master` 7ebfa5f18) is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-equip-item-shield` onto the current `upstream/master` if it moved; push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-equip-item-shield.md` (attach `equip-item-shield-before.png`), then the PR from `pr-equip-item-shield.md` (attach `equip-item-shield-after.png`) with `Fixes #<issue>`, and put the PR number into the issue.
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
