---
type: task
title: 'Upstream PR: push and open the Test_gemrb_core full-path ctest fix'
description: 'User decides whether to submit (the bug shows only with NoDefaultCurrentDirectoryInExePath set), then pushes pr-ctest-multiconfig to austinyw/gemrb and opens the issue then the PR from the drafts; a short session checks them and records the links.'
status: draft
task_state: rejected
priority: 7
size: XS
parent: upstream-ctest-multiconfig
depends_on: [/tasks/upstream-ctest-multiconfig.md]
touches: [gemrb-wt/pr-ctest-multiconfig, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Upstream PR: push and open the Test_gemrb_core full-path ctest fix

## Goal
Either the issue and PR for [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md) are open on github.com/gemrb/gemrb and linked in [GemRB reference](/reference/gemrb-reference.md), or the user decided not to submit and the branch is dropped.

## For the user
0. **Decide whether to submit.** On a stock Windows shell ctest starts `Test_gemrb_core` (AppVeyor passes). It fails only when `NoDefaultCurrentDirectoryInExePath` is set, which Claude Code's shells do. The fix is one line and matches the plugin tests, but "a bug maintainers cannot reproduce on a stock system is not a PR" ([upstream MR conventions](/reference/gemrb-upstream-mrs.md), 3a); here they can reproduce it by setting the variable (the issue's steps say so). If not submitting: `git -C D:\Downloads\gemrb\gemrb worktree remove D:\Downloads\gemrb\gemrb-wt\pr-ctest-multiconfig`, delete the branch and the two pr-text files, set this task `done` with the reason.
1. Push: `git -C D:\Downloads\gemrb\gemrb-wt\pr-ctest-multiconfig push origin pr-ctest-multiconfig` (1 signed commit `4020553f6` on upstream/master `722720dd5`).
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-ctest-multiconfig.md` (bug-report template).
3. Open the PR from `D:\Downloads\gemrb\pr-text\pr-ctest-multiconfig.md`, replacing `#<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-ctest-multiconfig?expand=1`. Then put the PR number into the issue's `A fix is ready: PR #<number>.` line.

## Then (a short session)
Check the issue, PR and pushed commit against the drafts (including the closing line), record both links in GemRB reference, set `done`. [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md) edits the same `ADD_TEST` block: rebase whichever lands second.

## Done when
- The issue and PR exist and match the drafts, or the decision not to submit is recorded here.

Closed (user, 2026-12-05): not submitted. It fails only with `NoDefaultCurrentDirectoryInExePath` set (Claude Code shells), not on a stock setup.
