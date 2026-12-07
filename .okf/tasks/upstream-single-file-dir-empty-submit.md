---
type: task
title: 'Push and open the PR: Upstream: a resource folder with one file is skipped as empty'
description: 'The user pushes pr-single-file-dir-empty and opens the issue and PR prepared by upstream-single-file-dir-empty; a short session records the links.'
status: draft
task_state: done
parent: upstream-single-file-dir-empty
priority: 3
size: XS
depends_on: [/tasks/upstream-single-file-dir-empty.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream: a resource folder with one file is skipped as empty

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-single-file-dir-empty](/tasks/upstream-single-file-dir-empty.md) prepares the commit and texts.

## Result (2026-12-06)
Submitted by the user: issue https://github.com/gemrb/gemrb/issues/2644, PR https://github.com/gemrb/gemrb/pull/2645, **merged 2026-12-06** by lynx (merge `e8efabeaf`), issue closed. PR head `e71001db2` = local `pr-single-file-dir-empty`; the issue ends with `A fix is ready: PR #2645.` Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-sync-1206](/tasks/upstream-pr-sync-1206.md)).

## Goal
The PR for `pr-single-file-dir-empty` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Check the work task's evidence against "Everything verified for real" (demo game, one-file `sounds` and `movies` folders, before/after logs) and rebase onto current upstream/master if it moved (`tools/upstream_check.py lint` flags a stale base).
2. The user pushes `pr-single-file-dir-empty` to `origin` (austinyw/gemrb), opens the issue from `D:\Downloads\gemrb\pr-text\issue-single-file-dir-empty.md`, then the PR from `pr-single-file-dir-empty.md` with `Fixes #<issue>`, then edits the issue's last line to the PR number.
3. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-06, worker check)
- Step 1 done: the work task's evidence meets "Everything verified for real" (demo game with a one-file `sounds` folder and a one-file `movies` folder holding IWD2's `WOTC.mve`; before: `Empty directory given` and `Couldn't find 'greeting'`; after: `Found 'greeting.ogg' in 'Sounds'`, `HasResource` True). After `git fetch upstream`, `tools/upstream_check.py lint D:/Downloads/gemrb/gemrb-wt/pr-single-file-dir-empty` reports 0 findings and no stale base. The branch is the single commit `c009e64c8 ResourceManager::AddSource: don't skip folders with one file`, and its worktree is clean.
- Not pushed yet: `git ls-remote origin` has no `pr-single-file-dir-empty`, and `gh pr list` / `gh issue list -R gemrb/gemrb --author austinyw` show no matching PR or issue.
- **User:** push `pr-single-file-dir-empty` to `origin`, open the issue from `D:\Downloads\gemrb\pr-text\issue-single-file-dir-empty.md`, then the PR from `pr-single-file-dir-empty.md` (`Fixes #<issue>`), then put the PR number in the issue's last line. Then promote this task back to `open` for step 3.
