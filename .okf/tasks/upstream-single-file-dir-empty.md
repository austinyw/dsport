---
type: task
title: 'Upstream: a resource folder with one file is skipped as empty'
description: 'ResourceManager::AddSource checks emptiness with `if (!++it)`, which steps past the first entry, so a directory source holding exactly one file (e.g. a movies folder with one movie) logs "Empty directory given" and is not added. Confirm in DirectoryIterator and fix upstream.'
status: draft
task_state: done
parent: upstream-bik-rdft-channels
priority: 9
size: S
touches: [gemrb-wt/pr-single-file-dir-empty]
tags: [gemrb, upstream, resources, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream: a resource folder with one file is skipped as empty

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Goal
A game folder source (movies, override, sounds...) that holds a single file is used.

## Context
- Seen in [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (2026-12-05) on upstream 722720dd5: the demo game's `movies` folder with only `TESTMOV.mve` logged `Empty directory given: ...\movies (Movies)` and `PlayMovie` could not find the movie; adding a second file fixed it.
- `gemrb/core/ResourceManager.cpp:81-84`: `DirectoryIterator it(path); if (!++it) { ... Empty directory given ...; return false; }` — the pre-increment moves past the first entry before testing. Unknown whether the iterator also yields `.`/`..` on some platforms (which may be why `++` is there); check `DirectoryIterator` on Windows and POSIX.

## Approach
1. Read `DirectoryIterator` (`core/System/VFS.cpp`) to see what the first entry is per platform.
2. Test the iterator itself (`if (!it)`) with `Files` flags as `CachedDirectoryImporter::Refresh` does, keeping `.`/`..` out.
3. Test a one-file folder on Windows; add a unit test if `tests/` covers VFS.

## Done when
A commit on `pr-single-file-dir-empty` is ready to push and the task is `needs-user`, or the task is closed as not a bug with the reason. (Per "Who does what", the work task ends `done` and the push is [upstream-single-file-dir-empty-submit](/tasks/upstream-single-file-dir-empty-submit.md).)

## Result (2026-12-05)
- **Cause confirmed:** `DirectoryIterator(path)` calls `Rewind()`, which already reads the first entry; default flags `Files | Directories` skip `Hidden` (name starting with `.`), so `.`/`..` never appear on any platform. `!++it` therefore tests the second entry. Introduced by a762097f2 (in v0.9.5). Affects only `PLUGIN_RESOURCE_DIRECTORY` sources: Movies, Sounds (+ i18n), CustomFonts, save folders (`SaveGameIterator`, always several files).
- **Fix:** `c009e64c8` on `pr-single-file-dir-empty` (base upstream e4bb74900): `if (!it)`. One line; a folder with no files and no subfolders is still skipped.
- **Verified for real** (`D:\Downloads\gemrb\gemrb-build\single-file-dir-test\run.py <install> <label>`: copies the demo game, leaves only `greeting.ogg` in `sounds`, adds IWD2's `WOTC.mve` as the only file in `movies`, patches `Start.py` to print `HasResource` and call `PlayMovie`/`PlaySound`, runs on the hidden desktop). Before (`pr-bcs-trigger-id-bounds-install`, upstream code): `Empty directory given` for both, `Couldn't find 'greeting'`, `HasResource("WOTC", 2)` False. After (`pr-single-file-dir-empty-install`): no warning, `Found 'greeting.ogg' in 'Sounds'`, `HasResource` True. Before with a second movie added: True (the parent task's observation). IWD2's `.mve` files are Bink (`BIKi`), so they cannot play on an MSVC build without BIKPlayer ([upstream-bik-msvc-ldexpf](/tasks/upstream-bik-msvc-ldexpf.md)); the sound is the playback evidence. No installed game ships a one-file folder (checked BG/BG2/IWD/PST EE, IWD, IWD2: smallest are 2-file `lang/*/movies`), so the trigger is a mod or user folder.
- `/code-review medium` on the branch: no blocking findings. Pre-existing Win32 `opendir` leak filed as [upstream-win32-opendir-long-path-leak](/tasks/upstream-win32-opendir-long-path-leak.md); "no unit test" nit not taken (no test reaches `ResourceManager::AddSource` without plugin scaffolding, which upstream treats as bogus tests).
- Unit tests: 280 passed, 2 known VFS failures. clang-format 17 clean, `upstream_check.py lint` 0 findings. Texts: `D:\Downloads\gemrb\pr-text\issue-single-file-dir-empty.md`, `pr-single-file-dir-empty.md`.
