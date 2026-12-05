---
type: task
title: 'Upstream #2620 review: detect a block without CO or RS where it is read, keep no invalid ResponseBlock'
description: 'lynx (2026-12-05): like the #2608 trigger change, detect the problem closer to its origin; do not persist invalid ResponseBlocks. Rework CacheScript / ReadResponseBlock accordingly and prepare the reply.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Upstream #2620 review round 1

PR https://github.com/gemrb/gemrb/pull/2620 (issue #2619), branch `pr-bcs-null-response-set` (`D:\Downloads\gemrb\gemrb-wt\pr-bcs-null-response-set`, head `8a9b02ae3`), work task [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md).

## The review (lynx, 2026-12-05 07:23)
> Like with the trigger change, this should detect the problem closer to its origin. We don't want to persist invalid ResponseBlocks.

"The trigger change" is #2608 (merged 2026-12-05, `e4bb74900`): round 1 there moved the check into `ReadTrigger`, which logs and returns nullptr instead of keeping bad state ([upstream-bcs-trigger-id-bounds-review](/tasks/upstream-bcs-trigger-id-bounds-review.md)). Do the same here: the reader of the block (`ReadResponseBlock` / `ReadCondition` / `ReadResponseSet`) rejects a block without CO or RS with a log line, so `CacheScript` never stores one.

## Do
- Rework on current upstream/master (it now has #2608).
- Verify for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): reproduce on a stock setup through the shipped code path, show the reworked fix on that same path (before and after), rebase onto current upstream/master, `tools/upstream_check.py lint` exit 0, `/code-review medium <target>`, then write the reply and the updated PR text to `D:\Downloads\gemrb\pr-text\` and a push script for the user.
- The stacked [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md) branch is rebased onto the result.

## Done when
The reworked commit and reply are ready for the user, with real before/after evidence; a `-submit` task carries the push.
