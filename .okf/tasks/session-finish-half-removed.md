---
type: task
title: 'session.py finish/drop: survive a half-removed worktree'
description: 'When git unregisters a worktree but Windows cannot delete its folder (a shell still in it), finish exits after the merge and every retry fails, so the branch and claim stay behind.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/session.py]
tags: [workflow, worktrees, session]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:30:00Z
---

# session.py finish/drop: survive a half-removed worktree

## Goal
Seen 2026-11-28 (talk-unreachable-npc): `session.py finish` merged into main, then `remove_worktree` ran `git worktree remove --force`. Git unregistered the worktree, but the folder could not be deleted ("Permission denied": some shell still had it as cwd, although ExitWorktree keep had run). `remove_worktree` then `sys.exit`s, so the branch delete and the claim release never ran. Retries fail too: `finish` says "no commits beyond main (use drop)", and `drop` fails in `remove_worktree` with "is not a working tree". The session had to delete the branch and pop the claim by hand.

## Context
- [Task workflow](/project/task-workflow.md) "Parallel sessions (worktrees)"; [Parallel worktree sessions](/tasks/session-worktrees.md).
- `tools/session.py` `remove_worktree`, `finish`, `drop`.

## Approach
- In `remove_worktree`: if the path is no longer in `git worktree list --porcelain` (or git reports "is not a working tree"), treat it as removed; try `shutil.rmtree`, and if the folder stays, warn ("empty folder left, delete it once no shell is in it") instead of exiting.
- `finish` on a branch already merged into main (no commits beyond main) with a claim still held: finish the cleanup (branch `-d`, release the claim) instead of pointing to `drop`.
- `start`'s orphan adoption must skip a claim whose worktree is gone or no longer registered.
- Optionally `git worktree prune` before removing.

## Done when
Simulated case (claim plus branch, worktree unregistered, folder kept open or left on disk): `finish` and `drop` complete, release the claim and delete the branch, and only print a warning about the folder. A normal `start` → `finish` still works.

## Depends on
- Nothing.
