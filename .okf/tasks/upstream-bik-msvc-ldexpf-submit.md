---
type: task
title: 'Push and open the PR: Upstream PR: BIKPlayer is never built with MSVC'
description: 'The user pushes pr-bik-msvc-ldexpf and opens the issue and PR prepared by upstream-bik-msvc-ldexpf; a short session records the links.'
status: draft
task_state: done
parent: upstream-bik-msvc-ldexpf
priority: 3
size: XS
depends_on: [/tasks/upstream-bik-msvc-ldexpf.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream PR: BIKPlayer is never built with MSVC

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bik-msvc-ldexpf](/tasks/upstream-bik-msvc-ldexpf.md) prepares the commit and texts.

## Goal
The PR for `pr-bik-msvc-ldexpf` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Check the work task's evidence against "Everything verified for real" (stock MSVC configure before/after, upstream AppVeyor log, Bink movie played before/after) and rebase onto current upstream/master if it moved (`tools/upstream_check.py lint` flags a stale base).
2. The user pushes `pr-bik-msvc-ldexpf` to `origin` (austinyw/gemrb), opens the issue from `D:\Downloads\gemrb\pr-text\issue-bik-msvc-ldexpf.md`, then the PR from `pr-bik-msvc-ldexpf.md` with `Fixes #<issue>`, then edits the issue's last line to the PR number.
3. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Ready to push (2026-12-06, interactive session)
Picked as one of five PRs for the next batch (user: at most 6 open at a time). Rebased onto upstream/master `2ef491df3` (the 11 new upstream commits touch none of its files; same diff, `patch-id` checked), signed: `bb414ac8f`. `upstream_check.py lint`: 0 findings; no `.okf/` path; no open duplicate upstream (`gh search`). Drafts normalised (`Title:` first line, closing `A fix is ready: PR #<number>.`; `#<vfs issue>` links the MakeDirectories issue). The user runs `pwsh -File D:\Downloads\gemrb\pr-text\submit-5.ps1` (push, issue, PR, issue link; state in `pr-text\.submit\state.json`); then a short session checks and records the links.

## Result (2026-12-06, done)
Submitted by the user (`submit-5.ps1`): issue #2627, PR #2628. Checked: the pushed head matches the branch, the PR says `Fixes #`, the issue ends with `A fix is ready: PR #`, the bodies are the drafts. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Review rounds are handled inline, without tasks (user, 2026-12-05).
