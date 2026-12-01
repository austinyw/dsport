---
type: task
title: 'Remove the Dark Sun junctions left in the workspace root'
description: 'gemrb-folder-layout moved the games to D:\Downloads\gemrb\games and left junctions at the old paths for branches made before the move. Remove them once no such branch is left.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/gemrb-folder-layout.md]
touches: [.okf/reference/repository-layout.md]
tags: [workflow, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T16:00:00Z
---

# Remove the Dark Sun junctions left in the workspace root

## Goal
`D:\Downloads\gemrb\Dark Sun` and `D:\Downloads\gemrb\Dark Sun 2` are directory junctions to `D:\Downloads\gemrb\games\Dark Sun` and `...\games\Dark Sun 2`. They exist only so task branches made before [gemrb-folder-layout](/tasks/gemrb-folder-layout.md) (whose `tools/paths.py` still looks in the root) keep building. Remove them when none is left.

## Approach
1. `session.py status`: every claimed branch must contain the gemrb-folder-layout merge (`git merge-base --is-ancestor <that merge> task/<slug>`). If one does not, leave it and try again later.
2. `D:\Downloads\gemrb\gemrb-build\tracy-install` has its own junctions `Dark Sun` and `Dark Sun 2` pointing at the root ones: point them at `D:\Downloads\gemrb\games\...` directly (`Remove-Item` on a junction removes only the link; then `New-Item -ItemType Junction`).
3. Remove the two root junctions (only the link: `(Get-Item 'D:\Downloads\gemrb\Dark Sun').Delete()`), and their line in [Repository layout](/reference/repository-layout.md).

## Done when
No junction named `Dark Sun*` in `D:\Downloads\gemrb`, and a build plus `harness.py --all` pass.
