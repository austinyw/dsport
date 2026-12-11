---
type: task
title: 'Push and open the PR: dim dialog choices already picked (#1245)'
description: 'The user pushes the branch from upstream-dim-spoken-dialog-choices and opens the PR against the existing issue gemrb/gemrb#1245; a short session checks it and records the link.'
status: draft
task_state: done
parent: upstream-dim-spoken-dialog-choices
priority: 4
size: XS
depends_on: [/tasks/upstream-dim-spoken-dialog-choices.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# Push and open the PR: dim dialog choices already picked (#1245)

## Goal
The work from [upstream-dim-spoken-dialog-choices](/tasks/upstream-dim-spoken-dialog-choices.md) is an open PR on
github.com/gemrb/gemrb that fixes issue #1245.

## User steps
0. Claude: check that #1245 is still open and that no other PR covers it.
1. If upstream/master moved on, ask Claude to rebase first.
2. `git -C D:\Downloads\gemrb\gemrb push origin <branch>` (the branch the work task records; check the author
   e-mail first, as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md)).
3. Open the PR from the draft in `D:\Downloads\gemrb\pr-text`, with `Fixes #1245`. No new issue: it exists.

## Then (Claude, short session)
Check the PR against the draft and the pushed commit, record the link in
[GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran,
and set this task `done`. Review rounds are handled inline, not as new tasks.

## Done when
The PR link is recorded in GemRB reference.

## All-games test (2026-12-10)
Tested on BG1, BG2, IWD and IWD2 (each game's own looping dialog, master and the fix, bit on and off): the picked reply is grey only with the bit set and the fix. PR text has a table per game. PST tested later the same day without a save (leave AR0202 before Morte's opening, the stock SOEGO speaks `DDRNGHGD`): option-red px 1904 -> 1682 with the fix and bit on, unchanged with the bit off and on master; the send-ready PR text has the PST row. All 5 games done. Details: `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md`.

## Colour (2026-12-10)
The user tried it in BG2 and asked for a slightly dimmer red instead of grey: `TA_LB_SPOKEN` is now 0xb40000ff (option red is 0xff0000), commit amended to `834afe2bb` (signed), submit script updated. Rerun on BG1, BG2, PST, IWD, IWD2 and BG2:EE (hover included) with the new build; PR text numbers and `options-compare.png` updated. Pre-send checks pass; the PR body says `Fixes #1245` (open issue by lynxlynxlynx, no other PR references it). Details: `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md`.

## Submitted (2026-12-10/11)
Result: submitted by the user: PR #2675 for the existing issue #1245 (head 834afe2bb). Checked 2026-12-11: body equals the sent text plus the three pictures, CI passed, Sonar gate OK, but its 1 issue is ours (OpenGUIEnhancementsWindow cognitive complexity 17 > 15 from the slot-8 check; fix offered to the user), no review comments apart from the user's own. Links in gemrb-reference.
