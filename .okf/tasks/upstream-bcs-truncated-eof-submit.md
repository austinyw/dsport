---
type: task
title: 'Push and open the PR: GameScript stops at a truncated or out of step script block'
description: 'The user pushes pr-bcs-truncated-eof (stacked on pr-bcs-null-response-set) and opens the issue and PR prepared by upstream-bcs-truncated-eof; a short session records the links.'
status: draft
task_state: open
priority: 4
size: XS
depends_on: [/tasks/upstream-bcs-truncated-eof.md, /tasks/upstream-bcs-null-response-set-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Push and open the PR: GameScript stops at a truncated or out of step script block

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md) prepares the commit and texts.

## Goal
The PR for `pr-bcs-truncated-eof` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Open the null response set PR first ([upstream-bcs-null-response-set-submit](/tasks/upstream-bcs-null-response-set-submit.md)): this branch is **stacked** on it (`2fdff3da0`, then the new commit `90421bdae`), since both change the same check in `CacheScript`. Either push it now and fill in "Builds on #<PR>" in the PR text, or wait until that PR is merged, rebase `pr-bcs-truncated-eof` onto upstream/master (drop the line "Builds on ..."), then push.
2. Push `pr-bcs-truncated-eof` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-bcs-truncated-eof.md`, then the PR from `pr-bcs-truncated-eof.md` with `Fixes #<issue>`.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md) to be verified for real again before the push.
