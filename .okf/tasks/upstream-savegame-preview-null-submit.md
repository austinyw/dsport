---
type: task
title: 'SaveGame preview: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-savegame-preview-null to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-savegame-preview-null.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-savegame-preview-null-submit.md]
tags: [gemrb, upstream, saves, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:30:00Z
---

# SaveGame preview: push the branch, open the GemRB issue and PR

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md) prepares the commit and texts.

## Goal
The `GemRB_SaveGame` null-preview fix from [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md) is an open issue and PR on github.com/gemrb/gemrb.

## Context
- Branch `pr-upstream-savegame-preview-null` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-savegame-preview-null`), one signed commit on upstream/master `cd2140f1a`: one line in `gemrb/plugins/GUIScript/GUIScript.cpp`.
- Drafts: `D:\Downloads\gemrb\pr-text\issue-savegame-preview-null.md` and `pr-savegame-preview-null.md`.
- Author e-mail: check it before the push (the GitHub no-reply address keeps the private one off GitHub), as in [bcs-upstream-patch-submit](/tasks/bcs-upstream-patch-submit.md).

## User steps
0. Claude: search gemrb/gemrb open issues and PRs for duplicates (`SaveGame` preview, `SpriteFromPy` crash).
1. If upstream/master moved on, ask Claude to rebase first (or push as is: one line).
2. `git -C D:\Downloads\gemrb\gemrb push origin pr-upstream-savegame-preview-null`
3. Open the issue from `issue-savegame-preview-null.md` (bug report template), then the PR from `pr-savegame-preview-null.md` with `Fixes #<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-upstream-savegame-preview-null?expand=1`.

## Then (Claude, short session)
Check the issue and PR against the drafts and the pushed commit, record both links in [GemRB reference](/reference/gemrb-reference.md), run `tools/upstream_check.py sonar <PR>` once the analysis ran, and set this task `done`.

## Done when
Both links are recorded in GemRB reference.

Reopened (user, 2026-12-05): waits for [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md) to be verified for real again before the push.

## Checked before the push (unattended worker, 2026-12-05)
- Parent [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md) is `done` (verified for real again), so the reopen condition is met.
- Not pushed yet: `git ls-remote origin pr-upstream-savegame-preview-null` is empty; no PR from `austinyw` for it.
- Branch is one signed commit (`G`) on upstream/master `e4bb74900`, which is still current master: no rebase needed.
- Duplicates: no open issue/PR. Related closed issue #2511 (QuickSave crash in `SpriteFromPy`), fixed in `26efe5a0c` by passing `GemRB.GetGamePreview()` from the GUISAVE callers; the C++ `preview = nullptr` default stayed, which our commit fixes. Added a `Related: #2511` line to `pr-savegame-preview-null.md`.
- Author e-mail is still the private one (as for `bcs-upstream-patch`, where the user left it); switch to the GitHub no-reply address before the push if wanted.

User: do steps 2-3 above, then reply with the issue and PR numbers.

## Ready to push (2026-12-06, interactive session)
Picked as one of five PRs for the next batch (user: at most 6 open at a time). Rebased onto upstream/master `2ef491df3` (the 11 new upstream commits touch none of its files; same diff, `patch-id` checked), signed: `31b558e2f`. `upstream_check.py lint`: 0 findings; no `.okf/` path; no open duplicate upstream (`gh search`). Drafts normalised (`Title:` first line, closing `A fix is ready: PR #<number>.`; `#<vfs issue>` links the MakeDirectories issue). The user runs `pwsh -File D:\Downloads\gemrb\pr-text\submit-5.ps1` (push, issue, PR, issue link; state in `pr-text\.submit\state.json`); then a short session checks and records the links.

## Result (2026-12-06, done)
Submitted by the user (`submit-5.ps1`): issue #2633, PR #2634. Checked: the pushed head matches the branch, the PR says `Fixes #`, the issue ends with `A fix is ready: PR #`, the bodies are the drafts. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Review rounds are handled inline, without tasks (user, 2026-12-05).
