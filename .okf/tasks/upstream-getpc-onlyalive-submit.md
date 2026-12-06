---
type: task
title: 'GetPC(onlyAlive): push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-getpc-onlyalive to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-getpc-onlyalive-submit.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# GetPC(onlyAlive): push the branch, open the GemRB issue and PR

## Goal
The `Game::GetPC` fix from [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) is an open issue and PR on github.com/gemrb/gemrb.

## Context
- Branch `pr-upstream-getpc-onlyalive` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-getpc-onlyalive`), one signed commit on upstream/master `5d6d54150`: the fix in `gemrb/core/Game.cpp` plus `gemrb/tests/core/Test_Game.cpp` (+1 line in `gemrb/CMakeLists.txt`).
- Drafts: `D:\Downloads\gemrb\pr-text\issue-getpc-onlyalive.md` and `pr-getpc-onlyalive.md`.
- Author e-mail: check it before the push (the GitHub no-reply address keeps the private one off GitHub), as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md).

## User steps
0. Claude (not done by the worker, `gh` was not permitted): search gemrb/gemrb open issues and PRs for `GetPC` / `PartyHasItem` crash duplicates.
1. If upstream/master moved on, ask Claude to rebase first (or push as is: the change is 1 file + a test).
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-getpc-onlyalive`
3. Open the issue from `issue-getpc-onlyalive.md` (bug report template), then the PR from `pr-getpc-onlyalive.md` with `Fixes #<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-upstream-getpc-onlyalive?expand=1`.

## Then (Claude, short session)
Check the issue and PR against the drafts and the pushed commit, record both links in [GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran, and set this task `done`.

## Done when
Both links are recorded in GemRB reference.

Reopened (user, 2026-12-05): waits for [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) to be verified for real again before the push.

## Ready to push (unattended worker, 2026-12-05)
- Parent [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) is `done` and verified for real on master (section "Verified for real"); the reopen condition above is met.
- Branch `pr-upstream-getpc-onlyalive` = `d6d5b74ba` (signed, `G`), on current upstream/master `e4bb74900` (no rebase needed); not on `origin` yet (`ls-remote` empty).
- Step 0 done: `gh search` for `GetPC` / `PartyHasItem` / `onlyAlive`: no open duplicate. Related: closed #2483 "EE: Crash on death of PC" (MarcelHB, 2026-04), where lynx added the `PartyHasItem` null check (the master `nullptr` skip) without finding the cause; this bug is very likely the cause. Both drafts now name #2483 (issue: after "Not game specific."; PR: after "No caller changes are needed").
- Author e-mail is the private one, as on every earlier PR branch (left as it was in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md)); change it before the push if wanted.
- **User:** do steps 2 and 3 above, then mark this `open` again for the short check session.

## Ready to push (2026-12-06, interactive session)
Picked as one of five PRs for the next batch (user: at most 6 open at a time). Rebased onto upstream/master `2ef491df3` (the 11 new upstream commits touch none of its files; same diff, `patch-id` checked), signed: `b005405cc`. `upstream_check.py lint`: 0 findings; no `.okf/` path; no open duplicate upstream (`gh search`). Drafts normalised (`Title:` first line, closing `A fix is ready: PR #<number>.`; `#<vfs issue>` links the MakeDirectories issue). The user runs `pwsh -File D:\Downloads\gemrb\pr-text\submit-5.ps1` (push, issue, PR, issue link; state in `pr-text\.submit\state.json`); then a short session checks and records the links.

## Result (2026-12-06, done)
Submitted by the user (`submit-5.ps1`): issue #2629, PR #2630. Checked: the pushed head matches the branch, the PR says `Fixes #`, the issue ends with `A fix is ready: PR #`, the bodies are the drafts. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Review rounds are handled inline, without tasks (user, 2026-12-05).
