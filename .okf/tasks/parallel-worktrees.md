---
type: task
title: 'Two sessions in parallel (worktrees)'
description: 'Make build, harness and logs path-configurable so two Claude sessions can work in separate git worktrees without overwriting each other.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/pickup-triggers.md]
touches: [tools/paths.py, tools/build_game.py, tools/harness.py, tools/reach.py, tools/plain/baf.py, tools/plain/dlgtrace.py, tools/region.py, CLAUDE.md, .okf/project/task-workflow.md, .okf/project/resume.md]
tags: [workflow, tools, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:30:00Z
---

# Two sessions in parallel (worktrees)

## Goal
Two Claude Code sessions, each in its own git worktree (`claude --worktree` / EnterWorktree, under
`dsport/.claude/worktrees/<name>`), can each build, run scenarios and read logs at the same time without
overwriting the other's files, and a worktree's build output can be removed in one step.

## Context
What is shared today (user question, 2026-11-26):
- `GEMRB = dirname(DSPORT)` in every tool: wrong inside `.claude/worktrees/<name>`.
- `GemRB/GUIScripts/darksun/` is written by `build_game.py` (step 5) and `harness.sync_guiscripts`: the last
  writer wins for both games.
- `build/ds1` (3.2 GB, holds GemRB.log: Logging.cpp writes it to GamePath), `build/cache`, `build/saves`,
  `build/harness/current`, `build/playlogs`, `darksun-ds1.cfg`, `darksun-ds1-test.cfg` are fixed paths
  (`build_game.py`, `harness.py`, `reach.py`, `plain/baf.py`, `plain/dlgtrace.py`).
- `extract/`, `ref/`, `.venv/` are gitignored, so a new worktree has none of them.
- `.okf/project/resume.md` and the generated `.okf/tasks/index.md` are rewritten by every session.
- Fine as is: the harness's hidden desktop `dsharness` (windows are found by pid); RAM (a build peaks at
  ~11 GB, the machine has 62 GB). The timing flakes (hostile_turn, set_door) may get worse under load.

## Approach
1. `tools/paths.py`: GEMRB = `$DS_GEMRB` (default: the folder above the main checkout, found with
   `git rev-parse --git-common-dir` when inside a worktree), OUT = `$DS_OUT` (default `<checkout>/build`),
   EXTRACT/REF = `$DS_EXTRACT`/`$DS_REF` (default: this checkout's folder if it exists, else the main
   checkout's). Game, cache, saves, playlogs, harness state and both cfg files live under OUT.
2. All tools import paths from it instead of computing them.
3. GUIScripts per build: copy the GemRB `GUIScripts` tree (demo + common modules) plus ours into
   `OUT/gui/GUIScripts/`, write `GUIScriptsPath=OUT/gui` into the cfg (InterfaceConfig.cpp:244, a native
   key); `sync_guiscripts` syncs there. After this, nothing is written into the GemRB folder.
4. `tools/clean_build.py`: remove a worktree's OUT (and its `work/`), print the space freed.
5. Workflow: one resume file per worktree (`resume.md` is per checkout; note that in CLAUDE.md), regenerate
   the task board after a merge instead of resolving conflicts; CLAUDE.md: two sessions are allowed in separate
   worktrees on tasks that `okf_tasks.py --plan 2` picks (disjoint `touches`); merge each branch into main.

## Done when
In the main checkout the build and all scenarios pass unchanged (default paths); then a worktree builds to
its own OUT and runs one scenario while the main checkout runs another, with neither touching the other's files
or the GemRB folder (check mtimes); `clean_build.py` removes the worktree's output.

## Depends on
- [PICKUP triggers](/tasks/pickup-triggers.md) (also edits `build_game.py`; finish it first)
