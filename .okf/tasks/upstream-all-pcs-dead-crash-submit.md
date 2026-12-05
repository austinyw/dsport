---
type: task
title: 'All-PCs-dead crash: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-all-pcs-dead-crash to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: open
priority: 7
size: XS
depends_on: [/tasks/upstream-all-pcs-dead-crash.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-all-pcs-dead-crash-submit.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:10:00Z
---

# All-PCs-dead crash: push the branch, open the GemRB issue and PR

## Goal
The fix from [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md) is an open issue and PR on github.com/gemrb/gemrb.

## Context
- Branch `pr-upstream-all-pcs-dead-crash` and the issue/PR drafts in `D:\Downloads\gemrb\pr-text`, as the work task records them.
- Author e-mail: check it before the push (the GitHub no-reply address), as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md).

## User steps
0. Claude: search gemrb/gemrb open issues and PRs for duplicates (`CanSave`, `CanPartyRest`, party death crash).
1. If upstream/master moved on, ask Claude to rebase first.
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-all-pcs-dead-crash`
3. Open the issue from `D:\Downloads\gemrb\pr-text\issue-upstream-all-pcs-dead-crash.md` (bug report template), then the PR from `pr-upstream-all-pcs-dead-crash.md` with `Fixes #<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-upstream-all-pcs-dead-crash?expand=1`.
4. Edit the issue's last line `A fix is ready: PR #<number>.` to the PR's number (`gh issue edit <n> -R gemrb/gemrb --body-file <file>`).

## Then (Claude, short session)
Check the issue and PR against the drafts and the pushed commit, record both links in [GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran, and set this task `done`.

## Done when
Both links are recorded in GemRB reference.

Reopened (user, 2026-12-05): waits for [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md) to be verified for real again before the push.
