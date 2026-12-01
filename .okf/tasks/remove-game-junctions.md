---
type: task
title: 'Remove the Dark Sun junctions left in the workspace root'
description: 'gemrb-folder-layout moved the games to D:\Downloads\gemrb\games and left junctions at the old paths for branches made before the move. Remove them once no such branch is left.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/gemrb-folder-layout.md, /tasks/chargen-ui-press-coverage.md]
touches: [.okf/reference/repository-layout.md, .okf/reference/tracy-profiling.md]
tags: [workflow, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T16:00:00Z
---

# Remove the Dark Sun junctions left in the workspace root

## Goal
`D:\Downloads\gemrb\Dark Sun` and `D:\Downloads\gemrb\Dark Sun 2` are directory junctions to `D:\Downloads\gemrb\games\Dark Sun` and `...\games\Dark Sun 2`. They exist only so task branches made before [gemrb-folder-layout](/tasks/gemrb-folder-layout.md) (whose `tools/paths.py` still looks in the root) keep building. Remove them when none is left.

Progress (2026-12-01): step 2 is done. The tracy-install junctions were dangling (they pointed at the long-gone `D:\Downloads\gemrb-win32-b33f0e7`, `Shaders` too) and now point at `games\...` and `D:\Downloads\gemrb\Shaders`. Steps 1 and 3 wait: `task/chargen-ui-press-coverage` was branched before the move (`git branch --list "task/*" --no-contains 60efc5d` lists it), hence the dependency on that task. If another old branch shows up then, wait for it too.

## Approach
1. `session.py status`: every claimed branch must contain the gemrb-folder-layout merge (`git merge-base --is-ancestor <that merge> task/<slug>`). If one does not, leave it and try again later.
2. (Done 2026-12-01.) Repoint the junctions in `D:\Downloads\gemrb\gemrb-build\tracy-install` at `D:\Downloads\gemrb\games\...` and the root `Shaders`.
3. Remove the two root junctions (only the link: `(Get-Item 'D:\Downloads\gemrb\Dark Sun').Delete()`), and their line in [Repository layout](/reference/repository-layout.md).

## Done when
No junction named `Dark Sun*` in `D:\Downloads\gemrb`, and a build plus `harness.py --all` pass.
