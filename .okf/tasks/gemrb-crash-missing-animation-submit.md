---
type: task
title: 'Push and open the PR: GemRB crashes when an actor stance has no animation BAM'
description: 'The user pushes pr-playsequence-missing-anim and opens the issue and PR prepared by gemrb-crash-missing-animation; a short session records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/gemrb-crash-missing-animation.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: GemRB crashes when an actor stance has no animation BAM

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md) prepares the commit and texts.

## Goal
The PR for `pr-playsequence-missing-anim` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues and PRs for the same fix (`gh search issues --repo gemrb/gemrb --state open PlaySequence`, also `SetSequence`, `animationfactory`); the unattended worker could not run `gh`. If one exists, comment there instead.
1. Push `pr-playsequence-missing-anim` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-playsequence-missing-anim.md`, then the PR from `pr-playsequence-missing-anim.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-04)
Submitted with the batch script (`D:\Downloads\gemrb\pr-text\batch-2026-12-04\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2613, PR https://github.com/gemrb/gemrb/pull/2614. Checked on GitHub: the PR head is the local `pr-playsequence-missing-anim` commit `c80fbf404`, the PR body starts with `Fixes #2613`, the issue ends with `A fix is ready: PR #2614.`; bodies are the drafts. No open upstream issue or PR covered the same fix (searched before submitting). Links recorded in [GemRB reference](/reference/gemrb-reference.md).
