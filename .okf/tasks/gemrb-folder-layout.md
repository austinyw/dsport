---
type: task
title: 'Folder layout: GemRB built from source, kept apart from the downloaded binary'
description: 'Done 2026-12-01. The workspace is reorganised: games in games\, one GemRB clone with worktrees in gemrb-wt\ (ship = b33f0e7), GemRB builds in gemrb-build\, Tracy captures in profiles\. The downloaded binary stays in the root until ship-own-gemrb-build.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/paths.py, tools/install.py, tools/rules.py, tools/ie/formats.py, AGENTS.md, .okf/reference/tracy-profiling.md, .okf/reference/gemrb-reference.md, .okf/reference/repository-layout.md, .okf/reference/gemrb-upstream-mrs.md, .okf/project/working-rules.md]
tags: [gemrb, workflow, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Folder layout: GemRB built from source, kept apart from the downloaded binary

## Goal
One obvious place for GemRB source, one for GemRB builds, and nothing that can be mistaken for the downloaded binary. dsport keeps working through `tools/paths.py` (`DS_GEMRB`, `DS_DS1`, `DS_DS2`).

**Result (2026-12-01):** games moved to `D:\Downloads\gemrb\games` (junctions left at the old paths for older branches: [remove-game-junctions](/tasks/remove-game-junctions.md)); the clone `D:\Downloads\gemrb\gemrb` got the `upstream` remote and the worktree `D:\Downloads\gemrb\gemrb-wt\ship` (branch `ship` = b33f0e7, verified identical to the deleted `dsport\ref` copy); `gemrb-tracy` split into `D:\Downloads\gemrb\gemrb-build` (vcpkg_installed, tracy-install, tracy-viewer) and `D:\Downloads\gemrb\profiles`, its stale CMake folders and patched source copy deleted (user's choice). `paths.py` has `ROOT` and `GAMES`; `DS_GEMRB` still defaults to the root binary until [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md). `install.py` needed no change (it takes `--gemrb`/`--source`). Layout documented in [Repository layout](/reference/repository-layout.md#workspace-outside-the-repo-since-2026-12-01).

## Before (2026-12-01)
```
D:\Downloads\gemrb-win32-b33f0e7\      the downloaded GemRB zip AND the workspace root
  gemrb.exe, *.dll, plugins\, GUIScripts\, demo\, unhardcoded\, override\ ...
  Dark Sun\, Dark Sun 2\               the original games (paths.py: GEMRB\Dark Sun)
  dsport\                              our repo; ref\gemrb-src = an unversioned copy of b33f0e7
  gemrb\                               git clone, origin = the user's fork, on master
  gemrb-tracy\                         another source copy + CMake build + vcpkg_installed (2 GB) + .tracy captures
  dsport_snapshots\, bg1_dialogue.jpg, dsun_dialogue.png
```
Three copies of GemRB source, and `paths.GEMRB` defaults to the folder above dsport, which is the binary.

## Proposal
```
D:\Downloads\gemrb\                    (the root, renamed by the user)
  dsport\                              unchanged
  games\Dark Sun\, games\Dark Sun 2\   original games, read only
  gemrb\                               the one clone: origin = user's fork, upstream = gemrb/gemrb
  gemrb-wt\                            git worktrees of gemrb\, never copies:
    ship\                              the commit we run (b33f0e7 today; later our patched branch if we ship our own)
    pr-<slug>\                         one per upstream-PR task, branched from upstream/master
  gemrb-build\                         only build output, never edited by hand
    vcpkg_installed\                   shared dependencies (moved from gemrb-tracy)
    ship\  ship-install\               CMake build dir and install; DS_GEMRB default points at ship-install
    pr-<slug>\  pr-<slug>-install\     per PR, for testing the fix in-game
    tracy\  tracy-install\             profiling build (USE_TRACY=ON)
  profiles\                            .tracy captures
```
- `dsport\ref\gemrb-src` becomes `gemrb-wt\ship` (update the docs that cite it).
- The downloaded binary is deleted once `ship-install` passes the full scenario suite ([gemrb-source-build](/tasks/gemrb-source-build.md), [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)).
- Renaming the root or moving dsport breaks every git worktree path and the claims file: do it with no session running, then `git worktree repair`.

## User's decision (2026-12-01)
Layout approved. The root becomes `D:\Downloads\gemrb` (renamed by the user, with no session running), so the clone is `D:\Downloads\gemrb\gemrb`: always write such paths in full in docs and tools. After the rename and moves, run `git worktree repair` in dsport.

Progress (2026-12-01): the root is renamed to `D:\Downloads\gemrb`; `git worktree list`, the worktrees' `.git` links and `.git/dsport-claims.json` already use it. [root-rename-paths](/tasks/root-rename-paths.md) replaced the old root name in AGENTS.md, GEMINI.md and the two reference concepts. The moves (games\, gemrb-wt\, gemrb-build\) are still to do.

## OKF bundle
Many concepts cite the old places (`ref/gemrb-src`, `gemrb-tracy`, the binary in the root). Update them in this task (search the bundle for the old paths) and run the `okf:validate` check; no full re-run of the bundle is needed.

## Done when
Folders moved, `paths.py`/`install.py` defaults follow them, AGENTS.md and the OKF concepts name the new places (no old path left in the bundle, `okf:validate` passes), and the full scenario suite passes.
