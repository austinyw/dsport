---
type: task
title: 'Push the #2653 GlobalTimer test suite'
description: 'The user pushes the GlobalTimer test commit from upstream-globaltimer-tests (onto #2653 or as a new PR) and posts its reply; a short session checks it and records it.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-globaltimer-tests.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Push the #2653 GlobalTimer test suite

Second half of [upstream-globaltimer-tests](/tasks/upstream-globaltimer-tests.md).

**Result (checked 2026-12-10):** pushed, #2653 head `53f4d02d5` (4 commits); reply posted 06:43 UTC; PR body has
the "GlobalTimer tests" section and 291/291. Recorded in the #2653 line of the GemRB reference. PR still open.

## For the user
#2653 is still open, so the tests went onto its branch `pr-fadefromcolor-underflow` (rebased on upstream/master `56871aa4a`, head `53f4d02d5`, 4 signed commits). The rebase means a force push:
```
git -C D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow fetch upstream
git -C D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow log --oneline upstream/master..pr-fadefromcolor-underflow
git -C D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow push --force-with-lease=pr-fadefromcolor-underflow:3100e2517252d0240b6438681792995fa32ac1d0 origin pr-fadefromcolor-underflow
```
(If upstream/master moved on since `56871aa4a`, rebase again first.) Then:
1. Post `D:\Downloads\gemrb\pr-text\reply-2653-globaltimer-tests.md` as a comment on #2653, replying to lynx's review.
2. Replace the PR body with `D:\Downloads\gemrb\pr-text\pr-fadefromcolor-underflow.md` (fill in the issue number in its first line; it gained a "GlobalTimer tests" section and 291/291).

## Then (short session)
Check the push and the reply on GitHub (`gh pr view 2653 -R gemrb/gemrb --comments`, or the new PR), record them in the #2653 line of [GemRB reference](/reference/gemrb-reference.md), set done.
