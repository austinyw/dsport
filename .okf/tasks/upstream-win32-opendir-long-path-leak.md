---
type: task
title: 'Upstream: Win32 opendir leaks its DIR on a too-long path'
description: 'VFS.cpp''s Windows opendir does `new DIR {}` and then returns nullptr without freeing it when the path is longer than _MAX_PATH - 5. Found by /code-review medium on pr-single-file-dir-empty; pre-existing, small.'
status: draft
task_state: proposed
parent: upstream-single-file-dir-empty
priority: 9
size: XS
touches: [gemrb-wt/pr-win32-opendir-long-path-leak]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream: Win32 opendir leaks its DIR on a too-long path

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Context
- `gemrb/core/System/VFS.cpp:89-96` (upstream e4bb74900): `auto dir = new DIR {};` then `if (strlen(filename) > _MAX_PATH - 5) return nullptr;` leaks `dir`. Every `DirectoryIterator` on such a path (e.g. `ResourceManager::AddSource`'s empty-folder check, save game listing) leaks one `DIR`.
- Pre-existing; found by `/code-review medium` on [upstream-single-file-dir-empty](/tasks/upstream-single-file-dir-empty.md).

## Approach
Move the length check before the allocation (or hold the `DIR` in a `std::unique_ptr` until success; SonarCloud flags new raw `new`). Verify for real: a GemRB build pointed at a game path over 255 characters on Windows, with a leak count before and after (e.g. CRT debug heap or a counter), or close as not worth a PR if no real path reaches it.

## Done when
A commit on `pr-win32-opendir-long-path-leak` is ready, or the task is closed with the reason.
