---
type: task
title: 'Push and open the PR: Upstream PR: unregister only the given global hotkey callback'
description: 'The user pushes pr-hotkey-callback-identity and opens the issue and PR prepared by upstream-hotkey-callback-identity; a short session records the links.'
status: draft
task_state: done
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

## Notes from the work task (2026-12-10)
- Commit `4cb6dabab` on `pr-hotkey-callback-identity` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-hotkey-callback-identity`), 9 files, +86/-47, includes `tests/core/Test_EventMgr.cpp`.
- Real runs covered the global-hotkey path only (`tools/gemrb_hotkey_unregister_test.py`); the per-window path (`Window::UnRegisterHotKeyCallback`, same cause, same fix) is not driven by a real trigger. If a maintainer asks, a non-global variant of that script (two buttons on one window, same key, delete the first) would show it.

## Status check (2026-12-10, worker)
- Not pushed yet: `git ls-remote origin pr-hotkey-callback-identity` returns nothing; the branch is still at `4cb6dabab` on top of `56871aa4a` (Merge #2664).
- No matching issue or PR on gemrb/gemrb (`gh pr list` / `gh issue list --author austinyw`: newest are #2655/#2654).
- Open for the user: step 1 (rebase onto `upstream/master`, push, open the issue from `D:\Downloads\gemrb\pr-text\issue-hotkey-callback-identity.md`, then the PR with `Fixes #<issue>`). A later session then does step 2.

## All-games test (2026-12-10)
Tested on all 5 classic games, master and the fix: the bug is in every game (3 of 3 runs per game) and the fix works in every game. PR and issue texts updated. Details, tools and logs: `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md`. Ready for the user's submit script.

## Submitted (2026-12-10/11)
Result: submitted by the user: issue #2671, PR #2672 (head 4cb6dabab, closes #2671). Checked 2026-12-11: bodies equal the sent texts, CI passed, Sonar gate OK (1 issue: master's old FIXME on a touched line), no review comments. Links in gemrb-reference.
