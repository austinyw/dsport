---
type: task
title: 'Push and open the PR: Upstream: HaveAnySpells() is always false'
description: 'The user pushes pr-haveanyspells and opens the issue and PR prepared by upstream-haveanyspells; a short session records the links.'
status: draft
task_state: open
priority: 3
size: XS
depends_on: [/tasks/upstream-haveanyspells.md]
parent: upstream-haveanyspells
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream: HaveAnySpells() is always false

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-haveanyspells](/tasks/upstream-haveanyspells.md) prepares the commit and texts.

## Goal
The PR for `pr-haveanyspells` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-haveanyspells` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-haveanyspells.md`, then the PR from `pr-haveanyspells.md` with `Fixes #<issue>`, then put the PR number into the issue's closing `A fix is ready: PR #<number>.` line.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-haveanyspells](/tasks/upstream-haveanyspells.md) to be verified for real again before the push.

Verified for real again (2026-12-05): see "Verified for real" in [upstream-haveanyspells](/tasks/upstream-haveanyspells.md); push `9ce907053` (rebased on upstream/master `e4bb74900`).
