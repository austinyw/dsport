---
type: task
title: 'Push and open the PR: Rest key in the death delay cancels the death window'
description: 'The user pushes pr-rest-cancels-death-window and opens the issue and PR prepared by upstream-rest-cancels-death-window; a short session records the links.'
status: draft
task_state: done
parent: upstream-rest-cancels-death-window
priority: 5
size: XS
depends_on: [/tasks/upstream-rest-cancels-death-window.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Push and open the PR: Rest key in the death delay cancels the death window

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-rest-cancels-death-window](/tasks/upstream-rest-cancels-death-window.md) prepared the commit and texts.

Port reason: the port uses protagonist mode 1 and the stock Rest key; a Rest press right after the protagonist dies leaves the game running without the death window.

## Goal
The PR for `pr-rest-cancels-death-window` (`8a9c02796`, `Game: keep the death window's timed event`) is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-rest-cancels-death-window` onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue, then the PR, from `D:\Downloads\gemrb\pr-text\upstream-rest-cancels-death-window.md`.
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## For the user (FYI)
The fix was verified on stock GOG BG2, not IWD: the IWD install no longer starts a GemRB new game with any build (pitfalls.md, 2026-12-10: `override\WorldMap.WMP` names a missing `WMAP1`; a GemRB install was copied into that folder on 12/8). IWD has no Rest key, so the real-key bug only reaches BG-style games and IWD2 (Z).

## Round 2 (2026-12-10)
The branch is now `49a5a7cd8` (warning on dropped events; review finding). Tested on BG1, BG2, IWD and IWD2 (PST not affected); the texts and the script's commit are updated. Details: `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md` and the work task's "Round 2".

## Submitted (2026-12-10/11)
Result: submitted by the user: issue #2673, PR #2674 (head 49a5a7cd8, closes #2673). Checked 2026-12-11: bodies equal the sent texts, CI passed, Sonar gate OK (1 issue: master's count parameter shadows enumerators, on the signature line the change extended), no review comments. Links in gemrb-reference.
