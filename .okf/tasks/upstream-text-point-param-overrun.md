---
type: task
title: 'Upstream PR (only if verifiable): point parameters step over the end of the string'
description: 'GenerateActionCore and GenerateTriggerCore skip "[", "." and "]" of a point with a blind src++, so a point at the end of the text steps past the NUL. Commit kept on pr-text-point-param-overrun; no visible effect on a stock setup yet, so no PR until one is found.'
status: draft
task_state: rejected
parent: upstream-text-action-param-overrun
priority: 7
size: S
depends_on: []
touches: [gemrb-wt/pr-text-point-param-overrun]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Upstream PR (only if verifiable): point parameters step over the end of the string

## Goal
Either show a real, visible effect of the point parser's over-read on a stock setup and submit the fix, or close this task.

## Context
- Split from [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md) on 2026-12-05: its second commit, `eec750eca GameScript: stop point parameters at the end of the string` (a `ParsePointParam` helper that skips a delimiter only when `*src` is not NUL, used by both `GenerateActionCore` and `GenerateTriggerCore`), is kept on branch `pr-text-point-param-overrun` in the GemRB clone (based on upstream/master e4bb74900).
- Why it was dropped: "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). On stock BG:EE through the console (`tools/gemrb_console_action_bgee_test.py`), `MoveToPoint(`, `MoveToPoint([300.400` and `MoveToPoint([123456789012345678` on STL-hardened master compile and run with no crash and nothing odd in the log. The engine's own `GenerateAction("MoveToPoint()")` (`RandomWalkContinuous`, every step) reads past the NUL too, but only within the `std::string`'s 16-byte small buffer, and the point is overwritten right after. No shipped DLG of the six installed IE games has an unbalanced point bracket.
- Possible real evidence: a run under a detector that sees reads past an allocation (MSVC `/fsanitize=address`, or full page heap via `gflags`, which is not installed here) with a point string long enough to leave the small buffer and end exactly at the heap allocation's end (31 chars with MSVC). Whether a detector run on console text counts as "real" is the user's call.
- Same class as [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) (other blind skips in the same file); the two could become one PR.

## Done when
A verified before/after recorded here and the PR prepared per the conventions (with its `-submit` task), or the task closed with the reason.

## Answer (user, 2026-12-07)
**Option 2, with a condition:** fold commit `eec750eca` into [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) "as long as it doesn't weaken the other PR". The blind-skips PR must still stand on its own reproduction; the point fix rides along only if it is the same kind of change in the same functions and does not need its own proof in the PR text. If folding would weaken it (an unproven claim, a harder review, a larger diff the maintainers could push back on), leave it out and set this task `rejected` with the reason.

## Open questions for the user (2026-12-06, answered above)
Nothing new can be shown on a stock setup: the earlier runs (see Context) found no crash or log difference, and no shipped DLG has an unbalanced point bracket. "Verify for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) says no PR without a reproduction, so this waits on your call:
1. Does a run under a memory detector count as real evidence? The run would be an MSVC `/fsanitize=address` build of upstream/master plus the fix, with a console `MoveToPoint([` string of 31 characters so the read past the NUL leaves the heap allocation. Admin rights for `gflags` full page heap would work too. If yes, set the task back to `open`; the next session builds with ASan, records the before/after here, and files the `-submit` task.
2. Or fold commit `eec750eca` (branch `pr-text-point-param-overrun`) into the [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md) PR. That PR already says "found by reading the code", which is the same kind of evidence.
3. Or close this task (`task_state: done`, reason: not verifiable on a stock setup) and leave the branch unpushed.

What was tried this session: re-read the task's earlier evidence and the conventions. No new run, because an ASan build only makes sense once question 1 is answered.

## Closed (user, 2026-12-10)
Rejected with [upstream-text-param-blind-skips](/tasks/upstream-text-param-blind-skips.md): not verifiable on a stock setup, outside port scope. Branch stays unpushed.
