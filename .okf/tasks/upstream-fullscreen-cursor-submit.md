---
type: task
title: 'Fullscreen cursor fix: review, hand over and record the PR'
description: 'After the user answers upstream-fullscreen-cursor: run the owed /code-review medium on pr-upstream-fullscreen-cursor (interactive session), fix what it finds, and once the user opened the PR record its link; or clean up if the user drops it.'
status: draft
task_state: needs-user
priority: 3
size: S
depends_on: [/tasks/upstream-fullscreen-cursor.md]
touches: [gemrb-wt/pr-upstream-fullscreen-cursor, gemrb-wt/test-upstream-fullscreen-cursor, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, input, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Fullscreen cursor fix: review, hand over and record the PR

## Goal
The fix from [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md) is reviewed, the PR is open on github.com/gemrb/gemrb and its link is in [GemRB reference](/reference/gemrb-reference.md).

## Needs the user (2026-12-02)
- The user approved `/code-review medium` on `pr-upstream-fullscreen-cursor` (commit `b06153845`, `upstream/master..HEAD`), but unattended workers may not run `/code-review` at any level. **This review is still owed**: run it in an interactive Claude Code session, then continue with the Approach below.
- Also pending from the user: their in-game check with `D:\Downloads\gemrb\gemrb-build\pr-upstream-fullscreen-cursor-demo.cfg` (demo, master) and `D:\Downloads\gemrb\gemrb-build\test-upstream-fullscreen-cursor-ds1.cfg` (Dark Sun, 0.9.5 backport).
- Not done by the worker: the `--fg` centre-case probe (it moves the real mouse, so it waits for a session where the user is not using the machine).

## Context
- Commit `b06153845` on `pr-upstream-fullscreen-cursor`; backport `9f3bb823d` on `test-upstream-fullscreen-cursor`. Numbers, PR text draft and open questions are in the parent task.
- The `/code-review medium` is blocked in unattended workers: do it in an interactive session ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Perfect commits").
- Check a build with `tools/gemrb_fullscreen_probe.py <install> 800x600 2 --cursor=100,500 --cursor-full=-200,300 --fg` (moves the real mouse: don't touch it while it runs).

## Approach
- Probe the centre case (`--cursor-full=-200,300`: expect game (400,300) after going windowed), which no `--fg` run has checked yet. If `upstream/master` moved: rebase, rebuild (`tools/gemrb_build.py`), rerun the probe and clang-format 17.
- Self-review note for the review: `mouseWarpPending` stays set if the switch causes no `SIZE_CHANGED` (fullscreen size equal to the window size), so a later manual resize would warp the pointer. Decide whether to clear it (for example on the next mouse motion).
- Review, fix, amend (signed), redo the backport cherry-pick, set `needs-user` for the push and PR.
- After the user opened the PR: record the link; remove the `test-` worktree and its build unless [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md) takes the patch.

## Done when
The PR link is recorded in GemRB reference (or the user dropped the PR and the worktrees and builds are gone).
