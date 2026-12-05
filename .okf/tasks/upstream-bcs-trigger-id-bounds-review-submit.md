---
type: task
title: 'Push #2608 round 1 and reply to lynx'
description: 'The user runs submit-2608-round1.ps1: force-push the reworked ReadTrigger commit (log and return nullptr), update the PR title and description, post the reply. Then check SonarCloud.'
status: draft
task_state: needs-user
priority: 2
size: XS
depends_on: [/tasks/upstream-bcs-trigger-id-bounds-review.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T02:00:00Z
---

# Push #2608 round 1 and reply to lynx

Second half of [upstream-bcs-trigger-id-bounds-review](/tasks/upstream-bcs-trigger-id-bounds-review.md).

## For the user
Run `D:\Downloads\gemrb\pr-text\submit-2608-round1.ps1`. It:
- force-pushes `pr-bcs-trigger-id-bounds` (`de9bf475f`, with the lease on the old head `3ac1e77d3`);
- sets the PR title and description from `pr-bcs-trigger-id-bounds-2.body.md`;
- posts `reply-bcs-trigger-id-bounds-1.md` as a comment.

## Then (a short session)
Check `git ls-remote origin pr-bcs-trigger-id-bounds` = `de9bf475f` and that the comment is on the PR. Run `tools/upstream_check.py sonar 2608`. Record the round in `.okf/reference/gemrb-reference.md` (#2608 entry).

## Done when
The push, the reply and the new description are on GitHub, the SonarCloud gate has passed, and the reference entry is updated.
