---
type: task
title: 'Push and open the PR: Upstream: HaveAnySpells() is always false'
description: 'The user pushes pr-haveanyspells and opens the issue and PR prepared by upstream-haveanyspells; a short session records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-haveanyspells.md]
parent: upstream-haveanyspells
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream: HaveAnySpells() is always false

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-haveanyspells](/tasks/upstream-haveanyspells.md) prepares the commit and texts.

## Goal
The PR for `pr-haveanyspells` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-haveanyspells` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-haveanyspells.md`, then the PR from `pr-haveanyspells.md` with `Fixes #<issue>`, then put the PR number into the issue's closing `A fix is ready: PR #<number>.` line.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-haveanyspells](/tasks/upstream-haveanyspells.md) to be verified for real again before the push.

Verified for real again (2026-12-05): see "Verified for real" in [upstream-haveanyspells](/tasks/upstream-haveanyspells.md); push `9ce907053` (rebased on upstream/master `e4bb74900`).

## Pre-push check (2026-12-05, worker)
- Evidence in [upstream-haveanyspells](/tasks/upstream-haveanyspells.md) "Verified for real (second pass)" meets "Everything verified for real": stock demo game, real compiled BCS with trigger 0x4032, spell from the CRE spell table, before/after on the same build and path. Local `pr-haveanyspells` = `9ce907053`; drafts `issue-haveanyspells.md` and `pr-haveanyspells.md` exist in `D:\Downloads\gemrb\pr-text\`.
- Not pushed yet (`git ls-remote origin pr-haveanyspells` empty; no matching issue or PR on gemrb/gemrb). **User:** do step 1, then set this task back to `open` so a session can do step 2.

## Ready to push (2026-12-06, interactive session)
Picked as one of five PRs for the next batch (user: at most 6 open at a time). Rebased onto upstream/master `2ef491df3` (the 11 new upstream commits touch none of its files; same diff, `patch-id` checked), signed: `df8fd3bdd`. `upstream_check.py lint`: 0 findings; no `.okf/` path; no open duplicate upstream (`gh search`). Drafts normalised (`Title:` first line, closing `A fix is ready: PR #<number>.`; `#<vfs issue>` links the MakeDirectories issue). The user runs `pwsh -File D:\Downloads\gemrb\pr-text\submit-5.ps1` (push, issue, PR, issue link; state in `pr-text\.submit\state.json`); then a short session checks and records the links.

## Result (2026-12-06, done)
Submitted by the user (`submit-5.ps1`): issue #2631, PR #2632. Checked: the pushed head matches the branch, the PR says `Fixes #`, the issue ends with `A fix is ready: PR #`, the bodies are the drafts. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Review rounds are handled inline, without tasks (user, 2026-12-05).
