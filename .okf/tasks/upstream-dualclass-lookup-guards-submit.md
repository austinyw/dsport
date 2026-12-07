---
type: task
title: 'Push and open the PR: IsDualClassedDetailed table lookup guards'
description: 'The user pushes pr-dualclass-lookup-guards and opens the issue and PR prepared by upstream-dualclass-lookup-guards; a short session records the links.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-dualclass-lookup-guards
priority: 9
size: XS
depends_on: [/tasks/upstream-dualclass-lookup-guards.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---
# Push and open the PR: IsDualClassedDetailed table lookup guards

## Goal
Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-dualclass-lookup-guards](/tasks/upstream-dualclass-lookup-guards.md) prepared the commits and the texts.

## Done when
The PR for `pr-dualclass-lookup-guards` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps (user)
1. Push `pr-dualclass-lookup-guards` (three commits on upstream/master 722720dd5, 0b3a112ea..56b1db041; worktree `D:\Downloads\gemrb\gemrb-wt\pr-dualclass-lookup-guards`) to `origin` (austinyw/gemrb). It is independent of #2618 (same function, different lines; the branches merge cleanly), so it can go up before #2618 is merged.
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-dualclass-lookup-guards.md`, then the PR from `pr-dualclass-lookup-guards.md` with `Fixes #<issue>`, then edit the issue's last line to the PR number.

## Steps (session)
Check both against the drafts and the pushed commits (`git ls-remote origin pr-dualclass-lookup-guards`), record the links in [GemRB reference](/reference/gemrb-reference.md) and in [upstream-dualclass-lookup-guards](/tasks/upstream-dualclass-lookup-guards.md), set `done`. If upstream/master moved on `GUICommon.py` before the push, rebase first (`tools/upstream_check.py lint` flags a stale base). Remove the GemRB worktree once the PR is merged.

Reopened (user, 2026-12-05): waits for [upstream-dualclass-lookup-guards](/tasks/upstream-dualclass-lookup-guards.md) to be verified for real again before the push.
2026-12-05: verified for real on stock BG2:EE (UDPRINCE in the party, 14 tracebacks before, none after), branch rebased onto upstream/master e4bb74900; see the parent's log. Decide there whether a creature that only joins by `CreatePlayer`/console counts as the real trigger.
2026-12-06 (worker): still not pushed (`git ls-remote origin pr-dualclass-lookup-guards` empty, no PR or issue by austinyw for it on gemrb/gemrb). Branch now 4b47b0955..29b6399d6 on e4bb74900; upstream/master has no new commit on `GUICommon.py` since e4bb74900 and `git merge-tree` against upstream/master is clean, so it can be pushed as is. Waiting on the user's Steps 1-2.
