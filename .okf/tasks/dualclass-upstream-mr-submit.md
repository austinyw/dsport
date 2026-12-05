---
type: task
title: 'Push and open the PR: IsDualClassedDetailed scans all set MULTI bits'
description: 'The user pushes pr-dualclass-upstream-mr and opens the issue and PR prepared by dualclass-upstream-mr; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/dualclass-upstream-mr.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: IsDualClassedDetailed scans all set MULTI bits

## Goal
Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [dualclass-upstream-mr](/tasks/dualclass-upstream-mr.md) prepared the commit and the texts.

## Done when
The PR for `pr-dualclass-upstream-mr` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps (user)
1. Push `pr-dualclass-upstream-mr` (one commit, a48314f85, on upstream/master 722720dd5; worktree `D:\Downloads\gemrb\gemrb-wt\pr-dualclass-upstream-mr`) to `origin` (austinyw/gemrb).
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-dualclass-upstream-mr.md`, then the PR from `pr-dualclass-upstream-mr.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Steps (session)
Check both against the drafts and the pushed commit (`git ls-remote origin pr-dualclass-upstream-mr`), record the links in [GemRB reference](/reference/gemrb-reference.md) and in [dualclass-upstream-mr](/tasks/dualclass-upstream-mr.md), set `done`. Remove the GemRB worktree once the PR is merged.

## Result (2026-12-04)
Submitted with the batch script (`D:\Downloads\gemrb\pr-text\batch-2026-12-04\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2617, PR https://github.com/gemrb/gemrb/pull/2618. Checked on GitHub: the PR head is the local `pr-dualclass-upstream-mr` commit `a48314f85`, the PR body starts with `Fixes #2617`, the issue ends with `A fix is ready: PR #2618.`; bodies are the drafts. No open upstream issue or PR covered the same fix (searched before submitting). Links recorded in [GemRB reference](/reference/gemrb-reference.md).
