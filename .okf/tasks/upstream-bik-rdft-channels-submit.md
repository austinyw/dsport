---
type: task
title: 'Push and open the PR: Upstream PR: stereo RDFT Bink audio is queued as one channel'
description: 'The user pushes pr-bik-rdft-channels and opens the issue and PR prepared by upstream-bik-rdft-channels; a short session records the links.'
status: draft
task_state: open
priority: 3
size: XS
depends_on: [/tasks/upstream-bik-rdft-channels.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream PR: stereo RDFT Bink audio is queued as one channel

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) prepares the commit and texts.

## Goal
The PR for `pr-bik-rdft-channels` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-bik-rdft-channels` (one commit, `d113c4d37`) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-bik-rdft-channels.md`, then the PR from `pr-bik-rdft-channels.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) to be verified for real again before the push.
