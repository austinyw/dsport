---
type: task
title: 'Folder layout: GemRB built from source, kept apart from the downloaded binary'
description: 'Approved 2026-12-01. Reorganise the workspace so GemRB is one git clone with a worktree per line of work (shipped commit, each upstream PR), all builds land in one build folder, and the downloaded win32 binary can be deleted. Proposal below; needs the user''s OK before anything moves.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/paths.py, tools/install.py, AGENTS.md, .okf/reference/tracy-profiling.md, .okf/reference/gemrb-reference.md]
tags: [gemrb, workflow, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Folder layout: GemRB built from source, kept apart from the downloaded binary

## Goal
One obvious place for GemRB source, one for GemRB builds, and nothing that can be mistaken for the downloaded binary. dsport keeps working through `tools/paths.py` (`DS_GEMRB`, `DS_DS1`, `DS_DS2`).

## Today (2026-12-01)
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
