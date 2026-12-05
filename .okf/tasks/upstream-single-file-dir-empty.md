---
type: task
title: 'Upstream: a resource folder with one file is skipped as empty'
description: 'ResourceManager::AddSource checks emptiness with `if (!++it)`, which steps past the first entry, so a directory source holding exactly one file (e.g. a movies folder with one movie) logs "Empty directory given" and is not added. Confirm in DirectoryIterator and fix upstream.'
status: draft
task_state: proposed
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
A commit on `pr-single-file-dir-empty` is ready to push and the task is `needs-user`, or the task is closed as not a bug with the reason.
