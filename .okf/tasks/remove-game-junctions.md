---
type: task
title: 'Remove the Dark Sun junctions left in the workspace root'
description: 'gemrb-folder-layout moved the games to D:\Downloads\gemrb\games and left junctions at the old paths for branches made before the move. Remove them once no such branch is left.'
status: draft
task_state: done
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

Result (2026-12-01): done. Every `task/*` branch contains 9efa811 (the gemrb-folder-layout merge on main; 60efc5d, an earlier copy of it, is in no branch, so `--no-contains 60efc5d` lists every branch) and its `tools/paths.py` reads `games\`; no config, profile or doc used the root paths; both root junctions were deleted (links only, `games\` intact) and their line dropped from Repository layout. The `tracy-install` junctions stay (that install needs its own). Build and `harness.py --all` pass.

Progress (2026-12-01): step 2 was done first: the tracy-install junctions were dangling and now point at `games\...` and `D:\Downloads\gemrb\Shaders`.

## Approach
1. `session.py status`: every claimed branch must contain the gemrb-folder-layout merge (`git merge-base --is-ancestor <that merge> task/<slug>`). If one does not, leave it and try again later.
2. (Done 2026-12-01.) Repoint the junctions in `D:\Downloads\gemrb\gemrb-build\tracy-install` at `D:\Downloads\gemrb\games\...` and the root `Shaders`.
3. Remove the two root junctions (only the link: `(Get-Item 'D:\Downloads\gemrb\Dark Sun').Delete()`), and their line in [Repository layout](/reference/repository-layout.md).

## Done when
No junction named `Dark Sun*` in `D:\Downloads\gemrb`, and a build plus `harness.py --all` pass.
