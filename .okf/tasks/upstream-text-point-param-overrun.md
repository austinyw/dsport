---
type: task
title: 'Upstream PR (only if verifiable): point parameters step over the end of the string'
description: 'GenerateActionCore and GenerateTriggerCore skip "[", "." and "]" of a point with a blind src++, so a point at the end of the text steps past the NUL. Commit kept on pr-text-point-param-overrun; no visible effect on a stock setup yet, so no PR until one is found.'
status: draft
task_state: proposed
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
