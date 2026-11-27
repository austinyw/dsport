---
type: task
title: 'Sessions manage their own worktrees and claim tasks'
description: 'tools/session.py start/finish: each session claims a free task (shared claims file, no touches overlap), works it in its own worktree, merges into main and cleans up, without the user running git.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/parallel-worktrees.md]
touches: [tools/session.py, tools/okf_tasks.py, tools/paths.py, CLAUDE.md, .okf/project/task-workflow.md, .gitignore]
tags: [workflow, tools]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T12:00:00Z
---

# Sessions manage their own worktrees and claim tasks

## Goal
The user starts `claude` in `dsport/` and says "continue" (or names a task), as often as they like in parallel. Each
session creates its own worktree, takes a task no other session holds and whose `touches` do not overlap a held
one, merges its branch into main when done and removes the worktree (user request, 2026-11-26: "I don't want to
manage git worktrees manually"; "they should know not to pick the same task").

**Result (2026-11-26):** `tools/session.py start|finish|drop|status`; claims in `<main>/.git/dsport-claims.json` under a lock file; `okf_tasks.py --ready/--plan` skip held tasks (the board itself shows committed states only, so main's index.md stays clean); per-worktree `SESSION.md` (gitignored); CLAUDE.md session loop. Tested in a throwaway clone: two starts claim different tasks with disjoint touches and refuse a held one; finish merges both (one with an index.md conflict, regenerated); a stale index.md in main no longer blocks the merge; drop needs --force for unmerged commits; an orphan (3 h idle) is adopted once; start refuses inside a worktree. In the real repo: start --new, EnterWorktree path, ExitWorktree keep, drop.

## Context
- [Task workflow](/project/task-workflow.md) "Parallel sessions"; `tools/paths.py` (worktree-aware paths).
- A worktree's own task files cannot show another worktree's `in-progress`: the claim must live outside the branches.
  `git rev-parse --git-common-dir` (main's `.git/`) is shared by all worktrees and never committed.
- EnterWorktree branches from origin by default and this repo has no remote: create the worktree with
  `git worktree add` from main's HEAD and enter it with EnterWorktree `path`.
- A worktree that is a shell's cwd cannot be deleted (Permission denied): leave it (ExitWorktree keep) first.

## Approach
1. `tools/session.py start [--task slug | --new slug]` (from the main checkout): under a lock file, read
   `.git/dsport-claims.json`, drop claims whose worktree is gone; adopt an orphan (worktree idle > 2 h) if one
   exists, else claim the first ready task (`okf_tasks.ready`) not held and with no `touches` overlap; `git worktree
   add .claude/worktrees/<slug> -b task/<slug>`; print the path.
2. `tools/session.py finish <slug>` (from the main checkout): branch committed and worktree clean; merge
   `--no-ff` into main; a conflict only in `.okf/tasks/index.md` is resolved by regenerating it, any other conflict
   aborts the merge with a message (merge main into the branch in the worktree, retest, finish again); then
   clean_build, `git worktree remove`, `git branch -d`, release the claim.
3. `session.py status`: claims, worktrees, idle time. `okf_tasks.py --ready/--plan` skip held tasks.
4. Per-worktree resume file `SESSION.md` at the worktree root (gitignored), so merges never conflict on
   `resume.md`; main's `resume.md` is left to the main checkout.
5. CLAUDE.md: the session loop.

## Done when
Two `start` calls in a row claim two different tasks with disjoint `touches`; `status` shows both; `finish` merges
a committed branch into main (with an index.md conflict auto-resolved) and removes the worktree; the second
claim's worktree is removed with `drop`.

## Depends on
- [Two sessions in parallel](/tasks/parallel-worktrees.md)
