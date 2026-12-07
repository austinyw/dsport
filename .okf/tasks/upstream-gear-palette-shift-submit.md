---
type: task
title: 'Push and open the PR: weapon, offhand and helmet parts always get colour gradient 0'
description: 'The user pushes pr-gear-palette-shift and opens the issue and PR prepared by upstream-gear-palette-shift; a short session records the links.'
status: draft
task_state: done
parent: upstream-gear-palette-shift
priority: 6
size: XS
depends_on: [/tasks/upstream-gear-palette-shift.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: weapon, offhand and helmet parts always get colour gradient 0

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) prepares the commit and texts.

## Goal
The PR for `pr-gear-palette-shift` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (`gh` was not used by the unattended work session).
1. Push `pr-gear-palette-shift` (one commit, 4dd45a75c, on upstream/master 722720dd5, not stacked) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-gear-palette-shift.md`, then the PR from `pr-gear-palette-shift.md` with `Fixes #<issue>`, then put the PR number into the issue's last line.
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Open for the user
- Not checked in a real game: no IE game data with weapon overlays is on this PC and the demo has none. The evidence is the new live unit test (fails on master, passes with the fix). The in-game look is checked in the port by [sprite3d-gear-colours-show](/tasks/sprite3d-gear-colours-show.md) once a GemRB with the fix runs it. If you have BG2 installed, a quick look at a recoloured weapon (e.g. a long sword in the attack stance) before/after would strengthen the PR.

Reopened (user, 2026-12-05): waits for [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) to be verified for real again before the push.

## Submitted (2026-12-07)
Submitted by the user 2026-12-07 (`pr-text\batch-2026-12-07\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2648 (image attached), PR https://github.com/gemrb/gemrb/pull/2649, open; PR head `282f8c040` = local `pr-gear-palette-shift` (rebased from `d8e700aa6`; the steps above name an older commit). Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-submit-1207](/tasks/upstream-pr-submit-1207.md)).
