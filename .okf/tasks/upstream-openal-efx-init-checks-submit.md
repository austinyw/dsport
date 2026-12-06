---
type: task
title: 'Push and open the PR: OpenAL EFX init checks'
description: 'The user pushes pr-openal-efx-init-checks and opens the issue and PR prepared by upstream-openal-efx-init-checks; a short session records the links.'
status: draft
task_state: rejected
priority: 3
size: XS
parent: upstream-openal-efx-init-checks
depends_on: [/tasks/upstream-openal-efx-init-checks.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: OpenAL EFX init checks

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-openal-efx-init-checks](/tasks/upstream-openal-efx-init-checks.md) prepared the three commits and the texts.

## Goal
The PR for `pr-openal-efx-init-checks` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## For the user
1. Rebase if upstream touched `gemrb/plugins/OpenALAudio/OpenALAudio.cpp` since 722720dd5 (`tools/upstream_check.py lint D:\Downloads\gemrb\gemrb-wt\pr-openal-efx-init-checks` flags a stale base), then `git -C D:\Downloads\gemrb\gemrb-wt\pr-openal-efx-init-checks push origin pr-openal-efx-init-checks`.
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-openal-efx-init-checks.md`, then the PR from `pr-openal-efx-init-checks.md` (`Fixes #<issue>`), then put the PR number into the issue's last line.

## Then (a short session)
Check the issue, PR and pushed commits against the drafts, run `tools/upstream_check.py sonar <PR>`, record the links in [GemRB reference](/reference/gemrb-reference.md), set `done`.

Reopened (user, 2026-12-05): waits for [upstream-openal-efx-init-checks](/tasks/upstream-openal-efx-init-checks.md) to be verified for real again before the push.

## Closed (user, 2026-12-06)
Rejected with [upstream-openal-efx-init-checks](/tasks/upstream-openal-efx-init-checks.md): nothing to push.
