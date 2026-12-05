---
type: task
title: 'Push #2608 round 1'
description: 'The user runs submit-2608-round1.ps1: force-push the reworked ReadTrigger commit (log and return nullptr), update the PR title and description (the user already replied to lynx, 2026-12-05 06:22). Then check SonarCloud.'
status: draft
task_state: done
priority: 2
size: XS
depends_on: [/tasks/upstream-bcs-trigger-id-bounds-review.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T02:00:00Z
---

# Push #2608 round 1

Second half of [upstream-bcs-trigger-id-bounds-review](/tasks/upstream-bcs-trigger-id-bounds-review.md).

## For the user
Run `D:\Downloads\gemrb\pr-text\submit-2608-round1.ps1`. It:
- force-pushes `pr-bcs-trigger-id-bounds` (`de9bf475f`, with the lease on the old head `3ac1e77d3`);
- sets the PR title and description from `pr-bcs-trigger-id-bounds-2.body.md`;

## Then (a short session)
Check `git ls-remote origin pr-bcs-trigger-id-bounds` = `de9bf475f`. Run `tools/upstream_check.py sonar 2608`. Record the round in `.okf/reference/gemrb-reference.md` (#2608 entry).

## Done when
The push and the new description are on GitHub, the SonarCloud gate has passed, and the reference entry is updated.

## Result (2026-12-05)
The user ran the script. `origin/pr-bcs-trigger-id-bounds` = `de9bf475f`; PR title and description updated (checked with `gh pr view`). SonarCloud re-analysed at 06:46Z: gate OK, 0 issues.
