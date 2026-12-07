---
type: task
title: 'Push and open the PR: GameScript stops at a truncated or out of step script block'
description: 'The user pushes pr-bcs-truncated-eof (stacked on pr-bcs-null-response-set) and opens the issue and PR prepared by upstream-bcs-truncated-eof; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-bcs-truncated-eof.md, /tasks/upstream-bcs-null-response-set-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Push and open the PR: GameScript stops at a truncated or out of step script block

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md) prepares the commit and texts.

## Result (2026-12-06)
Submitted by the user: issue https://github.com/gemrb/gemrb/issues/2646, PR https://github.com/gemrb/gemrb/pull/2647, **merged 2026-12-06** by lynx (merge `26e6e4401`), issue closed. PR head `900dfe4c8` = local `pr-bcs-truncated-eof`; the issue ends with `A fix is ready: PR #2647.` Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-sync-1206](/tasks/upstream-pr-sync-1206.md)).

## Goal
The PR for `pr-bcs-truncated-eof` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Open the null response set PR first ([upstream-bcs-null-response-set-submit](/tasks/upstream-bcs-null-response-set-submit.md)): this branch is **stacked** on it (`2fdff3da0`, then the new commit `90421bdae`), since both change the same check in `CacheScript`. Either push it now and fill in "Builds on #<PR>" in the PR text, or wait until that PR is merged, rebase `pr-bcs-truncated-eof` onto upstream/master (drop the line "Builds on ..."), then push.
2. Push `pr-bcs-truncated-eof` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-bcs-truncated-eof.md`, then the PR from `pr-bcs-truncated-eof.md` with `Fixes #<issue>`.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md) to be verified for real again before the push.

## Ready to push (2026-12-06)
- #2620 is merged (lynx, `766bde6bc`), so the branch is no longer stacked: `pr-bcs-truncated-eof` rebased onto upstream/master `2ef491df3`, dropping `debb64df5`; the one commit is now `e75927936` (signed, `%G?` = `G`; `git range-diff` shows it identical to `e4ab901c5`). `tools/upstream_check.py lint`: 0 findings.
- Evidence checked against "Everything verified for real": stock BG:EE, the shipped `BALDUR.bcs` cut off via `ModPath`, before (hangs, 19 M warnings, 2 GB) and after (logged once, game starts) plus an unchanged-file control (see [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md), "Verified for real"). Meets the rule.
- `pr-text\pr-bcs-truncated-eof.md`: removed the "Builds on #2620" line and "master + #2620" -> "master" (#2620 is in master now). Issue draft: added the closing `A fix is ready: PR #<number>.` line it was missing.
- No open upstream issue or PR for the same fix (`gh search` "truncated script", "ReadResponse", "CacheScript").

## Rebased and retested on master (2026-12-06)
- `pr-bcs-truncated-eof` rebased onto upstream/master `7ebfa5f18`: one commit `900dfe4c8` (`%G?` = `G`), range-diff identical to `e75927936` (kept as `pr-bcs-truncated-eof-pre-rebase`). `upstream_check.py lint`: 0 findings.
- `tools/gemrb_bcs_truncated_bgee_test.py` on stock BG:EE. Before = master `7ebfa5f18` (`gemrb-build\pr-next-trigger-object-install`): `ac` 16.85 M "confused" lines, 1.84 GB; `half` 18.49 M, 2.02 GB; game never starts. After = `900dfe4c8`: `ac` and `half` log "Script block truncated or not closed" once, `TRUNCTEST in game`, ~400 MB; `none` (unchanged file): no error, in game.
- PR text: BG:EE "ac" figures updated to this run (17 million, 1.8 GB).

**For the user:** `git -C D:\Downloads\gemrb\gemrb-wt\pr-bcs-truncated-eof push origin pr-bcs-truncated-eof` (new branch on origin, no force needed); open the issue from `pr-text\issue-bcs-truncated-eof.md`, then the PR from `pr-text\pr-bcs-truncated-eof.md` with `Fixes #<issue>`, then put the PR number into the issue's `A fix is ready: PR #<number>.` line. A short session then checks both and records the links in [GemRB reference](/reference/gemrb-reference.md).
