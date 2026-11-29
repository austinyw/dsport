---
type: task
title: 'session.py finish/drop: survive a half-removed worktree'
description: 'When git unregisters a worktree but Windows cannot delete its folder (a shell still in it), finish exits after the merge and every retry fails, so the branch and claim stay behind.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/session.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [workflow, worktrees, session]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:30:00Z
---

# session.py finish/drop: survive a half-removed worktree

## Goal
Seen 2026-11-28 (talk-unreachable-npc): `session.py finish` merged into main, then `remove_worktree` ran `git worktree remove --force`. Git unregistered the worktree, but the folder could not be deleted ("Permission denied": some shell still had it as cwd, although ExitWorktree keep had run). `remove_worktree` then `sys.exit`s, so the branch delete and the claim release never ran. Retries fail too: `finish` says "no commits beyond main (use drop)", and `drop` fails in `remove_worktree` with "is not a working tree". The session had to delete the branch and pop the claim by hand.

**Cause (found later the same day):** a background Bash task the session had started inside the worktree, a `until grep -q ...; do sleep 2; done` wait for the build whose patterns the build output never printed. It kept polling long after the build was done and held the folder as its cwd. ExitWorktree only moves the session's own shell; background tasks keep the cwd they started in. After TaskStop on it, the empty folder deleted at once.

**Result (2026-11-28):** `tools/session.py` now checks `registered_worktrees()` (using `git worktree list --porcelain` on Windows and `.git/worktrees/*/gitdir` under WSL), prunes worktrees before removal, treats an unregistered worktree folder as removed (`shutil.rmtree` + warning naming background tasks instead of exiting), lets `finish` clean up an already-merged branch/claim (even if the folder is held open or already deleted), skips unregistered worktrees in orphan adoption (and removes now-free empty leftover folders in `start`), and flags unregistered claims in `status`. Updated `AGENTS.md` and `.okf/project/task-workflow.md` with background-task stop and wait-loop rules. Verified all 8 simulated + normal scenarios in a throwaway Windows git repo and `status` under both Windows Python and WSL `python3`.

## Context
- [Task workflow](/project/task-workflow.md) "Parallel sessions (worktrees)"; [Parallel worktree sessions](/tasks/session-worktrees.md).
- `tools/session.py` `remove_worktree`, `finish`, `drop`.

## Approach
- In `remove_worktree`: if the path is no longer in `git worktree list --porcelain` (or git reports "is not a working tree"), treat it as removed; try `shutil.rmtree`, and if the folder stays, warn ("empty folder left, delete it once no shell is in it") instead of exiting.
- `finish` on a branch already merged into main (no commits beyond main) with a claim still held: finish the cleanup (branch `-d`, release the claim) instead of pointing to `drop`.
- `start`'s orphan adoption must skip a claim whose worktree is gone or no longer registered.
- Optionally `git worktree prune` before removing.
- Prevention, in the session loop (`AGENTS.md` step 3 and [Task workflow](/project/task-workflow.md) "Finish"): before leaving the worktree and running `finish`, stop every background task still running (e.g. `TaskStop` in Claude Code, `manage_task kill` in Antigravity), since one started in the worktree keeps the folder open. Wait loops must also match the command's real end (wait on the task's own completion notification, or match a line the tool really prints, e.g. `built ` for build_game.py) so they cannot poll forever.
- `remove_worktree`'s error message could name the likely cause: "a background task started in the worktree is still running".

## Done when
Simulated case (claim plus branch, worktree unregistered, folder kept open or left on disk): `finish` and `drop` complete, release the claim and delete the branch, and only print a warning about the folder. A normal `start` → `finish` still works.

## Depends on
- Nothing.
