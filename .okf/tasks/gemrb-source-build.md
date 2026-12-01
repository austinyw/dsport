---
type: task
title: 'Build GemRB b33f0e7 from source with debug symbols'
description: 'A repeatable RelWithDebInfo build of the shipped GemRB commit (with .pdb files) in its own folder, so crash dumps give real stacks and engine fixes can be tested in-game.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/gemrb-folder-layout.md]
touches: [tools/gemrb_build.py, .okf/reference/gemrb-source-build.md, .okf/reference/repository-layout.md, .okf/reference/index.md]
tags: [gemrb, build, debugging]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Build GemRB b33f0e7 from source with debug symbols

## Goal
`tools/gemrb_build.py <worktree> <name>` configures, builds and installs GemRB from a source tree into `gemrb-build\<name>-install` (layout: [gemrb-folder-layout](/tasks/gemrb-folder-layout.md)), as RelWithDebInfo with `.pdb` files. First use: the shipped commit `b33f0e7`.

Result (2026-12-01): `gemrb-build\ship-install` built (125 s, 46 pdbs) and passes the suite 74/74, the same as the shipped binary, once it uses the shipped SDL2.dll instead of vcpkg's (vcpkg's breaks 13 click scenarios: [sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md)). cdb loads private pdb symbols with source lines (checked on gemrb_core.dll; no crash dump from this build yet). How-to: [Building GemRB from source](/reference/gemrb-source-build.md).

## Context
- Why: a crash dump of the shipped binary (2026-12-01, item click on a stale build) only gave nearest-export names. With `.pdb`s, `cdbX64 -z <dump> -c ".ecxr; kn"` shows functions and lines. WinDbg is installed (`%LOCALAPPDATA%\Microsoft\WindowsApps\cdbX64.exe`); dumps land in `%LOCALAPPDATA%\CrashDumps`.
- The fullscreen fixes ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md), [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md)) need a local build to write and test.
- Recipe that already worked: [Profiling with Tracy](/reference/tracy-profiling.md) (VS 2022 BuildTools + bundled vcpkg, `C:\Program Files\CMake\bin\cmake.exe` 3.25, `-DSDL_BACKEND=SDL2 -DOPENGL_BACKEND=None`, absolute `VCPKG_INSTALLED_DIR`). Reuse its `vcpkg_installed` (2 GB) instead of building the dependencies again. Use `-DCMAKE_BUILD_TYPE`/`--config RelWithDebInfo`.
- Never build over the shipped install.

## Done when
- The install runs the full scenario suite with `DS_GEMRB` pointed at it and gets the same results as the shipped binary.
- A deliberate crash (or the next real one) gives a symbolised stack with cdb.
- How-to recorded in `.okf/reference/gemrb-source-build.md`.
