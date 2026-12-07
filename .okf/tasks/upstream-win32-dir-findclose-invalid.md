---
type: task
title: 'Upstream: Win32 DIR destructor calls _findclose on a handle it never opened'
description: 'VFS.cpp''s Windows DIR always calls _findclose(hFile), also with hFile 0 (readdir never ran) or -1 (_wfindfirst failed). Found by /code-review medium on pr-win32-opendir-long-path-leak; unverified, pre-existing.'
status: draft
task_state: rejected
parent: upstream-win32-opendir-long-path-leak
priority: 9
size: XS
touches: [gemrb-wt/pr-win32-dir-findclose-invalid]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Upstream: Win32 DIR destructor calls _findclose on a handle it never opened

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Context
- `gemrb/core/System/VFS.cpp` `struct DIR` (Windows): `~DIR() { _findclose(hFile); }` runs for every `DirectoryIterator` on a missing directory (`hFile == -1`) and for a DIR closed before the first `readdir` (`hFile == 0`). With the CRT's invalid parameter handler this may assert or set errno in debug builds; in release it is probably a silent failed `FindClose`.
- Same review, lower value: Windows `opendir` returns a DIR for a missing path (POSIX returns nullptr), and the too-long return leaves errno unset (POSIX: `ENAMETOOLONG`). Only worth a change if a real symptom shows.
- Found by `/code-review medium` on [upstream-win32-opendir-long-path-leak](/tasks/upstream-win32-opendir-long-path-leak.md).

## Approach
Reproduce first on a stock setup: a Debug (MSVC debug CRT) build iterating a missing folder (e.g. a profile path that does not exist); show an assert, a failed call count or another observable effect. Fix: close only a real handle (`hFile != 0 && hFile != -1`). No observable effect: close the task.

## Done when
A verified commit on `pr-win32-dir-findclose-invalid` is ready, or the task is closed with the reason.
