---
type: task
title: 'Push and open the PR: Offer the rest-dream null check to GemRB upstream'
description: 'The user pushes pr-drmtxt2-upstream-mr and opens the issue and PR prepared by drmtxt2-upstream-mr; a short session records the links.'
status: draft
task_state: needs-user
priority: 3
size: XS
depends_on: [/tasks/drmtxt2-upstream-mr.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: Offer the rest-dream null check to GemRB upstream

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md) prepares the commit and texts.

## Goal
The PR for `pr-drmtxt2-upstream-mr` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-drmtxt2-upstream-mr` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-drmtxt2-rest-dream.md`, then the PR from `pr-drmtxt2-rest-dream.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-04)
- Submitted with the batch script: issue https://github.com/gemrb/gemrb/issues/2611, PR https://github.com/gemrb/gemrb/pull/2612 (`Fixes #2611`; the issue's last line names #2612). Links are in [GemRB reference](/reference/gemrb-reference.md).
- SonarCloud failed the gate on the first head `04fe2d2df`: `cpp:S3776` at `Game.cpp:1920`, `Game::RestParty` cognitive complexity 28 > 25 (the null check was a nested `if` inside the `else`). Reworked: a `static bool HasTextDreams()` helper next to `TextDream` holds the `std::unique_ptr` check, and `RestParty` keeps its original `} else if (HasTextDreams()) {`. clang-format 17 clean, `upstream_check.py lint` exit 0, built with `gemrb_build.py` (0 warnings), `gemrb_rest_dream_test.py <install> fixed` passes (restparty, then daynight, alive after 15 s). Amended as signed `4b73819a1` (one commit; the PR text still fits).
- **Left:** force-push `4b73819a1` to `origin pr-drmtxt2-upstream-mr` (`git -C D:\Downloads\gemrb\gemrb push --force-with-lease=pr-drmtxt2-upstream-mr:04fe2d2df origin pr-drmtxt2-upstream-mr`), then `tools/upstream_check.py sonar 2612` once SonarCloud has rerun (exit 0), then set this task `done`.
