---
type: task
title: 'Push and open the PR: gear colour modifications tint the wrong palette'
description: 'The user pushes pr-gear-colormod-index (stacked on pr-gear-palette-shift) and opens the issue and PR prepared by upstream-gear-colormod-index; a short session records the links.'
status: draft
task_state: open
parent: upstream-gear-colormod-index
priority: 7
size: XS
depends_on: [/tasks/upstream-gear-colormod-index.md, /tasks/upstream-gear-palette-shift-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: gear colour modifications tint the wrong palette

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) prepares the commit and texts.

## Goal
The PR for `pr-gear-colormod-index` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first.
1. Open the gear-palette-shift PR first ([upstream-gear-palette-shift-submit](/tasks/upstream-gear-palette-shift-submit.md)): this branch is stacked on it (its first commit is 4dd45a75c). If that PR was merged or rewritten meanwhile, rebase `pr-gear-colormod-index` onto the new base first (a work session can do it).
2. Push `pr-gear-colormod-index` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-gear-colormod-index.md`, then the PR from `pr-gear-colormod-index.md` (fill in `#<gear-palette-shift PR>` and `Fixes #<issue>`), then put the PR number into the issue's last line.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Open for the user
- Not checked in a real game (no IE game with weapon overlays on this PC); the evidence is the live unit test, which fails without the fix.

Reopened (user, 2026-12-05): waits for [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) to be verified for real again before the push.
