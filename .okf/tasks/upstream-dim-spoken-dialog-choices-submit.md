---
type: task
title: 'Push and open the PR: dim dialog choices already picked (#1245)'
description: 'The user pushes the branch from upstream-dim-spoken-dialog-choices and opens the PR against the existing issue gemrb/gemrb#1245; a short session checks it and records the link.'
status: draft
task_state: open
parent: upstream-dim-spoken-dialog-choices
priority: 8
size: XS
depends_on: [/tasks/upstream-dim-spoken-dialog-choices.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# Push and open the PR: dim dialog choices already picked (#1245)

## Goal
The work from [upstream-dim-spoken-dialog-choices](/tasks/upstream-dim-spoken-dialog-choices.md) is an open PR on
github.com/gemrb/gemrb that fixes issue #1245.

## User steps
0. Claude: check that #1245 is still open and that no other PR covers it.
1. If upstream/master moved on, ask Claude to rebase first.
2. `git -C D:\Downloads\gemrb\gemrb push origin <branch>` (the branch the work task records; check the author
   e-mail first, as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md)).
3. Open the PR from the draft in `D:\Downloads\gemrb\pr-text`, with `Fixes #1245`. No new issue: it exists.

## Then (Claude, short session)
Check the PR against the draft and the pushed commit, record the link in
[GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran,
and set this task `done`. Review rounds are handled inline, not as new tasks.

## Done when
The PR link is recorded in GemRB reference.
