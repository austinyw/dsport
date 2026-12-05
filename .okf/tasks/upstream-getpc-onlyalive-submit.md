---
type: task
title: 'GetPC(onlyAlive): push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-getpc-onlyalive to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: open
priority: 3
size: XS
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-getpc-onlyalive-submit.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# GetPC(onlyAlive): push the branch, open the GemRB issue and PR

## Goal
The `Game::GetPC` fix from [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) is an open issue and PR on github.com/gemrb/gemrb.

## Context
- Branch `pr-upstream-getpc-onlyalive` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-getpc-onlyalive`), one signed commit on upstream/master `5d6d54150`: the fix in `gemrb/core/Game.cpp` plus `gemrb/tests/core/Test_Game.cpp` (+1 line in `gemrb/CMakeLists.txt`).
- Drafts: `D:\Downloads\gemrb\pr-text\issue-getpc-onlyalive.md` and `pr-getpc-onlyalive.md`.
- Author e-mail: check it before the push (the GitHub no-reply address keeps the private one off GitHub), as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md).

## User steps
0. Claude (not done by the worker, `gh` was not permitted): search gemrb/gemrb open issues and PRs for `GetPC` / `PartyHasItem` crash duplicates.
1. If upstream/master moved on, ask Claude to rebase first (or push as is: the change is 1 file + a test).
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-getpc-onlyalive`
3. Open the issue from `issue-getpc-onlyalive.md` (bug report template), then the PR from `pr-getpc-onlyalive.md` with `Fixes #<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-upstream-getpc-onlyalive?expand=1`.

## Then (Claude, short session)
Check the issue and PR against the drafts and the pushed commit, record both links in [GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran, and set this task `done`.

## Done when
Both links are recorded in GemRB reference.

Reopened (user, 2026-12-05): waits for [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) to be verified for real again before the push.
