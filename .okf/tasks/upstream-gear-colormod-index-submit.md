---
type: task
title: 'Push and open the PR: gear colour modifications tint the wrong palette'
description: 'The user pushes pr-gear-colormod-index (stacked on pr-gear-palette-shift) and opens the issue and PR prepared by upstream-gear-colormod-index; a short session records the links.'
status: draft
task_state: done
parent: upstream-gear-colormod-index
priority: 7
size: XS
depends_on: [/tasks/upstream-gear-colormod-index.md, /tasks/upstream-gear-palette-shift-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: gear colour modifications tint the wrong palette

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) prepares the commit and texts.

## Goal
The PR for `pr-gear-colormod-index` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first.
1. The gear-palette-shift PR it built on is merged (#2649); the branch is `ce1d9b8b5` on upstream/master `56871aa4a` (2026-12-10). If upstream changed its files since, the submit script stops: a work session rebases and rechecks.
2. Run `pwsh -File D:\Downloads\gemrb\pr-text\submit-2026-12-10.ps1 -IncludeGearColormod` (hotkey, rest and dim are already sent and are skipped). It pushes the branch, opens the issue and the PR from the send-ready texts in `pr-text\.submit-2026-12-10\`, links them, then opens the PR in the browser: drag `D:\Downloads\gemrb\pr-text\gear-colormod-index\gear-colormod-all-games.png` into the description at the end.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Open for the user
- Nothing blocks the push. Shown in stock BG:EE and in the GOG BG1, BG2, IWD and IWD2 (master vs the fix, plain-gear controls identical); PST can't show it. Details: [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) and `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md`.

Reopened (user, 2026-12-05): waited for [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) to be verified for real again before the push; done 2026-12-10.

## Submitted (2026-12-10/11)
Result: submitted by the user: issue #2676, PR #2677 (head ce1d9b8b5, closes #2676). Checked 2026-12-11: bodies equal the sent texts plus the picture, no comments; CI and Sonar were still running at the check. Links in gemrb-reference.
