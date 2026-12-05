---
type: task
title: 'Upstream PR: push and open the MakeDirectories drive-root fix'
description: 'The user pushes pr-makedirectories-drive-root to austinyw/gemrb, opens the issue then the PR from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: needs-user
priority: 5
size: S
depends_on: [/tasks/upstream-makedirectories-drive-root.md]
touches: [gemrb-wt/pr-makedirectories-drive-root, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T22:00:00Z
---

# Upstream PR: push and open the MakeDirectories drive-root fix

## Goal
Issue and PR for [upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md) are open on github.com/gemrb/gemrb and linked in [GemRB reference](/reference/gemrb-reference.md).

## For the user
1. Push: `git -C D:\Downloads\gemrb\gemrb-wt\pr-makedirectories-drive-root push origin pr-makedirectories-drive-root` (2 signed commits on upstream/master `e4bb74900`, rebased 2026-12-05).
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-makedirectories-drive-root.md` (bug-report template).
3. Open the PR from `D:\Downloads\gemrb\pr-text\pr-makedirectories-drive-root.md`, replacing `#<issue>`: `https://github.com/gemrb/gemrb/compare/master...austinyw:gemrb:pr-makedirectories-drive-root?expand=1`.

## Then (a short session)
Check the issue, PR and pushed commits against the drafts, record both links in GemRB reference, set `done`. Once upstream merges it, remove the two `KNOWN_FAILURES` entries in `tools/gemrb_build.py` (master-based builds then pass with 0 failures; 0.9.5 `ship` builds keep failing them).

## Done when
Both links are recorded in GemRB reference.

Reopened (user, 2026-12-05): waits for [upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md) to be verified for real again before the push.

Checked (2026-12-05, unattended session): the work task's [Verified for real](/tasks/upstream-makedirectories-drive-root.md) evidence meets the rule (stock 0.9.5 and master abort with `CachePath` on C:, the PR build starts the demo and fills the cache; control on D:). Branch `pr-makedirectories-drive-root` is 2 commits (`3a80572f8`, `d36f76c9f`) on upstream/master `e4bb74900`. Not pushed yet (`git ls-remote` on austinyw/gemrb has no such branch) and no issue or PR is open, so it waits on the user's steps 1-3 above.
