---
type: task
title: 'Upstream: Win32 opendir leaks its DIR on a too-long path'
description: 'VFS.cpp''s Windows opendir does `new DIR {}` and then returns nullptr without freeing it when the path is longer than _MAX_PATH - 5. Found by /code-review medium on pr-single-file-dir-empty; pre-existing, small.'
status: draft
task_state: done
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

## Result (2026-12-06)
- Commit `1d6b8f3f2` on `pr-win32-opendir-long-path-leak` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-win32-opendir-long-path-leak`, base upstream `7ebfa5f18`): the length check moves before the allocation; the `DIR` is a `std::make_unique` released on success (a moved raw `new` trips `cpp:S5025` in `upstream_check.py lint`).
- Verified with a temporary gtest (not committed; its code is in the issue text) building 100000 `DirectoryIterator`s on a 300-char path, process `PrivateUsage` delta: master 96612352 bytes, fixed 0 (both the first fix and the final unique_ptr form). Unit tests: 284 passed, 0 failures (`gemrb_build.py --only test`). clang-format 17 clean, lint 0 findings, no `.okf/` in the diff. 0.9.5 (ship tree) has the same code.
- Real reach: any `DirectoryIterator` on a path over 255 UTF-8 bytes (saves, override, CD paths); a non-ASCII path reaches that with far fewer characters, see [upstream-win32-opendir-utf8-length](/tasks/upstream-win32-opendir-utf8-length.md).
- Texts: `D:\Downloads\gemrb\pr-text\issue-win32-opendir-long-path-leak.md`, `pr-win32-opendir-long-path-leak.md`. Push and PR: [upstream-win32-opendir-long-path-leak-submit](/tasks/upstream-win32-opendir-long-path-leak-submit.md).
- `/code-review medium` on the branch: no finding in the change; four pre-existing ones in the Win32 dirent stand-in, filed as [upstream-win32-opendir-utf8-length](/tasks/upstream-win32-opendir-utf8-length.md) and [upstream-win32-dir-findclose-invalid](/tasks/upstream-win32-dir-findclose-invalid.md).
