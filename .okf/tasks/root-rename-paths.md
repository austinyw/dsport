---
type: task
title: 'Replace the old root name gemrb-win32-b33f0e7 after the rename'
description: 'The workspace root was renamed to D:\Downloads\gemrb; docs still named D:\Downloads\gemrb-win32-b33f0e7.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [AGENTS.md, GEMINI.md, .okf/reference/gemrb-reference.md, .okf/reference/tracy-profiling.md, .okf/tasks/gemrb-folder-layout.md]
tags: [workflow, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T14:00:00Z
---

# Replace the old root name gemrb-win32-b33f0e7 after the rename

## Goal
After the user renamed the workspace root to `D:\Downloads\gemrb` ([gemrb-folder-layout](/tasks/gemrb-folder-layout.md)), no committed file names the old root.

Result: AGENTS.md (venv example, GemRB launch folder), GEMINI.md (WSL paths) and the reference concepts gemrb-reference and tracy-profiling now say `D:\Downloads\gemrb`. Git needed nothing: the worktree links and the claims file already used the new root.

## Context
- Worktrees made before the rename carry the old text until they merge main; a worktree's `build/` holds absolute paths (cfg, gemrb_path.txt) and must be rebuilt after the rename.

## Done when
`grep -rn gemrb-win32-b33f0e7` over the committed files (outside `build/`, `work/`, `extract/`, `ref/`) finds only history (the "Today" listing in gemrb-folder-layout).

## Depends on
- None
