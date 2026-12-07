---
type: task
title: 'Upstream: Win32 opendir measures the path limit in UTF-8 bytes, not wide chars'
description: 'VFS.cpp''s Windows opendir rejects paths over _MAX_PATH - 5 UTF-8 bytes, so a short non-ASCII path (e.g. 130 Cyrillic chars = 260 bytes, well under 260 wide chars) lists as empty. Unverified; check whether a real install path reaches it.'
status: draft
task_state: rejected
parent: upstream-win32-opendir-long-path-leak
priority: 9
size: XS
touches: [gemrb-wt/pr-win32-opendir-utf8-length]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Upstream: Win32 opendir measures the path limit in UTF-8 bytes, not wide chars

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Context
- `gemrb/core/System/VFS.cpp` `opendir` (Windows): `if (strlen(filename) > _MAX_PATH - 5) return nullptr;` counts UTF-8 bytes, but the limit belongs to the wide string handed to `_wfindfirst`. A path of Cyrillic (2 bytes each) or CJK (3 bytes each) characters passes Windows' 260-char limit yet is refused, so `DirectoryIterator` sees an empty folder (saves, override, CD folders).
- Seen while fixing the leak on the same line ([upstream-win32-opendir-long-path-leak](/tasks/upstream-win32-opendir-long-path-leak.md)); not reproduced.

## Approach
Reproduce first: a GemRB install (demo game) under a folder whose UTF-8 path exceeds 255 bytes but stays under 255 characters; show a symptom (missing saves or override files). Fix: check the converted wide string's length instead. No real symptom: close it.

## Done when
A verified commit on `pr-win32-opendir-utf8-length` is ready, or the task is closed with the reason.
