---
type: task
title: 'SaveGame args: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-savegame-args to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: open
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

## Steps (user)
1. Submit [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md) first. If that PR is merged by then, rebase this branch onto upstream/master (only the last commit remains) and drop the "on top of #..." paragraph from the PR text; otherwise fill in its PR number there.
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-savegame-args`
3. Open the issue from `issue-savegame-args.md`, then the PR from `pr-savegame-args.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Done when
Both links are recorded in GemRB reference.
