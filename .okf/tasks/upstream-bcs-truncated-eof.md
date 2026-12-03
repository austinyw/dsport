---
type: task
title: 'Upstream PR: a BCS truncated inside a response hangs the loader; other silent BCS stops'
description: 'ReadResponse loops forever at EOF (ReadLine returns Error and leaves the old line), CacheScript drops the rest of a script silently when the line after a block is not CR, and ReadResponse may index actionflags with an invalid action ID.'
status: draft
task_state: todo
priority: 5
size: S
depends_on: [/tasks/upstream-bcs-null-response-set.md]
touches: [gemrb-wt/pr-bcs-truncated-eof]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Upstream PR: truncated BCS hangs the loader

## Goal
A compiled script cut off anywhere (or with stray lines) loads without hanging and logs the script name; no out-of-bounds flag reads.

## Context
Found by `/code-review medium` on [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md) (2026-12-03), pre-existing, not verified by a run:
1. `GameScript::ReadResponse` (ParseBCS.cpp ~266) reads the line after each action and loops until it starts with `RE`. At EOF `DataStream::ReadLine` returns `Error` without clearing `line` (DataStream.cpp ~112), so a file cut off after an action never ends the loop and pushes actions until memory runs out. Check ReadLine's return (also in ReadAction/ReadTrigger/ReadObject loops).
2. `CacheScript` (GameScript.cpp ~1850) reads and ignores the line after each block without checking it is `CR`; when the stream is out of step the next `ReadResponseBlock` sees a non-CR line and the rest of the script is dropped with no log. Log the same error as the null-block check (or when stopping before EOF).
3. Check `ReadResponse` ~248-259: after logging "Invalid script action ID!" it still reads `actionflags[aC->actionID]` (line ~259); if the ID can be >= MAX_ACTIONS, that is an out-of-bounds read like the one fixed in [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md).
Test like `tools/gemrb_bcs_null_rs_test.py` (append a block cut off after an AC line, without `RE`/`RS`/`CR`/`SC`). Same upstream workflow as other PR tasks, plus a `-submit` task. May fold into one PR if all three are small.
