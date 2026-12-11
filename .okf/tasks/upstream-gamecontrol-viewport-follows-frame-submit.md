---
type: task
title: 'Push and open the PR: Upstream: GameControl viewport follows its frame size'
description: 'The user pushes pr-gamecontrol-viewport-size and opens the issue and PR prepared by upstream-gamecontrol-viewport-follows-frame; a short session records the links.'
status: draft
task_state: needs-user
parent: upstream-gamecontrol-viewport-follows-frame
priority: 3
size: XS
depends_on: [/tasks/upstream-gamecontrol-viewport-follows-frame.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Push and open the PR: Upstream: GameControl viewport follows its frame size

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-gamecontrol-viewport-follows-frame](/tasks/upstream-gamecontrol-viewport-follows-frame.md) prepared the commit and texts.

## Goal
The PR for `pr-gamecontrol-viewport-size` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Why it matters
Port reason: the DS UI docks a BG2-style portrait column beside the map; with this fix in a GemRB release, the column can shrink the GameControl so the area's east strip (edge exits such as D2RG01 Exit0) stays reachable without hiding the column (parent: portrait-column-hides-area-edge).

## Steps
1. Rebase `pr-gamecontrol-viewport-size` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-gamecontrol-viewport-size`) onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-gamecontrol-viewport-size.md`, then the PR from `pr-gamecontrol-viewport-size.md` with `Fixes #<issue>` (and the issue's last line with the PR number).
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-11, worker check)
Still waiting on the user (step 1). Checked: `git ls-remote https://github.com/austinyw/gemrb.git refs/heads/pr-gamecontrol-viewport-size` returns nothing (not pushed); `gh pr list` / `gh issue list -R gemrb/gemrb --author austinyw` show no viewport PR or issue (latest are #2677/#2676). The local branch is ready: `4334fe40f GameControl::SizeChanged: resize the viewport with the frame`, 1 ahead of `upstream/master`; drafts `issue-gamecontrol-viewport-size.md` and `pr-gamecontrol-viewport-size.md` are in `D:\Downloads\gemrb\pr-text\`.
