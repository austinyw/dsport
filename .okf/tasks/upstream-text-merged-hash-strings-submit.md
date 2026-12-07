---
type: task
title: 'Push and open the PR: #-delimited merged-string parameters lose their context'
description: 'The user pushes pr-text-merged-hash-strings and opens the issue and PR prepared by upstream-text-merged-hash-strings; a short session records the links.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
priority: 4
size: XS
parent: upstream-text-parser-review-leftovers
depends_on: [/tasks/upstream-text-merged-hash-strings.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: #-delimited merged-string parameters lose their context

## Goal
Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-merged-hash-strings](/tasks/upstream-text-merged-hash-strings.md) prepares the commit and the texts. Becomes `needs-user` once that task is done.

## Done when
The PR for `pr-text-merged-hash-strings` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps (user)
1. Push `pr-text-merged-hash-strings` to `origin` (austinyw/gemrb).
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-text-merged-hash-strings.md`, then the PR from `pr-text-merged-hash-strings.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Steps (session)
Check both against the drafts and the pushed commits (`git ls-remote origin pr-text-merged-hash-strings`), record the links in [GemRB reference](/reference/gemrb-reference.md), set `done`.
