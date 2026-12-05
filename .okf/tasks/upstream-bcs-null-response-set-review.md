---
type: task
title: 'Upstream #2620 review: detect a block without CO or RS where it is read, keep no invalid ResponseBlock'
description: 'lynx (2026-12-05): like the #2608 trigger change, detect the problem closer to its origin; do not persist invalid ResponseBlocks. Rework CacheScript / ReadResponseBlock accordingly and prepare the reply.'
status: draft
task_state: in-progress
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

## Progress (2026-12-05)
- **Branch** `pr-bcs-null-response-set` reset onto upstream/master `e4bb74900` (has #2608); one signed commit `debb64df5` `ReadResponseBlock: reject a block without a condition or response set`. `ReadResponseBlock` (ParseBCS.cpp ~186) checks the condition right after `ReadCondition` and the response set right after `ReadResponseSet`, logs `Script block without a condition|response set, ignoring it and the rest of the script!` and returns nullptr; `CacheScript` is unchanged (it already stops at a null block). Old commit kept as local branch `backup/pr-bcs-null-response-set-r0` (`8a9b02ae3`, = origin). No script name in the message: `ReadResponseBlock` only has the stream, and a BIF stream's `filename` is the BIF's (SlicedStream copies it), so it would mislead; #2608's message names no script either.
- **Tests** (`tools/gemrb_bcs_null_rs_test.py`, install `gemrb-build\pr-bcs-null-response-set-install`, same build dir both times): master `e4bb74900` exits 0xc0000005 for `rs` and `co`; with `debb64df5` both alive after 15 s, the error logged once, the control block's DayNight runs.
- clang-format 17 on the changed lines: clean; `upstream_check.py lint`: 0 findings. CI on the old head `8a9b02ae3`: all green (SonarCloud gate passed, Actions, AppVeyor).
- **Texts** in `D:\Downloads\gemrb\pr-text\`: `pr-bcs-null-response-set-2.body.md` (new description; title = commit subject), `reply-bcs-null-response-set-1.md`. Push script `submit-2620-round1.ps1`.
