---
type: task
title: 'SaveGame args: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-savegame-args to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-savegame-args
priority: 8
size: XS
depends_on: [/tasks/upstream-savegame-args-fix.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-savegame-args-fix-submit.md]
tags: [gemrb, upstream, saves, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# SaveGame args: push the branch, open the GemRB issue and PR

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-savegame-args-fix](/tasks/upstream-savegame-args-fix.md) prepares the commit and texts. Same steps as [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md): Claude checks for duplicates, the user pushes and opens the issue and PR, a short session records both links in [GemRB reference](/reference/gemrb-reference.md) and runs `tools/upstream_check.py sonar <PR>`.

## What is ready (2026-12-05)
- Branch `pr-upstream-savegame-args` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-savegame-args`): one signed commit `GemRB_SaveGame: pick the call form by the first argument` **stacked on** `pr-upstream-savegame-preview-null` (`d72f40127`, same function), on upstream/master `e4bb74900`.
- Drafts: `D:\Downloads\gemrb\pr-text\issue-savegame-args.md`, `pr-savegame-args.md`.

## Status (2026-12-06, worker session)
- Checked GitHub: `pr-upstream-savegame-args` is not on `austinyw/gemrb` yet (`git ls-remote origin` lists only `pr-upstream-savegame-preview-null`); no SaveGame-args issue or PR upstream (`gh search issues/prs --repo gemrb/gemrb SaveGame`: only #2633, closed, and #2511, unrelated). No duplicate.
- Step 1 done: preview-null PR #2634 is merged (issue #2633 closed). Rebased the branch onto upstream/master `7ebfa5f18` with `git rebase --onto upstream/master d72f40127`: now one signed commit `877a078d0` (`%G?` = G). `git range-diff` reports it `=` to the old `b5ced102f`, and `GUIScript.cpp` on upstream/master is byte-identical to `d72f40127` (`git diff d72f40127 upstream/master -- gemrb/plugins/GUIScript/GUIScript.cpp` empty), so the earlier before/after tests still apply.
- Removed the "on top of #..." paragraph from `pr-savegame-args.md`.
- Waiting on the user for steps 2-3 (push, open issue then PR). Then a short session records the links and runs `tools/upstream_check.py sonar <PR>`.

## Steps (user)
1. Submit [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md) first. If that PR is merged by then, rebase this branch onto upstream/master (only the last commit remains) and drop the "on top of #..." paragraph from the PR text; otherwise fill in its PR number there.
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-savegame-args`
3. Open the issue from `issue-savegame-args.md`, then the PR from `pr-savegame-args.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Done when
Both links are recorded in GemRB reference.
