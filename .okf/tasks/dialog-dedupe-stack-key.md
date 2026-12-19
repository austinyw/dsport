---
type: task
title: 'Dialogs: leave the call stack out of a script-started dialog''s key when the dialog does not read it'
description: 'Stop translating copies at all: a dialog started from several call stacks is translated once per stack even when it reads nothing the stack sets, which costs DS1 Stage A time on 434 MB of identical output.'
status: draft
task_state: open
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: [/tasks/dialog-dedupe-output.md, /tasks/translation-dialog-cache.md]
touches: [tools/translate/driver.py, tools/translate/core.py, tests/scenarios]
tags: [build-speed, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T03:00:00Z
---

# Dialogs: leave the call stack out of the key when the dialog does not read it

**Why:** `driver.py` `script_dialog` keys a script-started dialog on `(chunk, off, stack, gname, seed)`. A different call stack can give a different result (the dialog may read a local the caller set), so each stack gets its own translation. For the ten DS1 `S125…` files it does not: they differ only in the header's `inside calls [...]` (e.g. `(125, '0x2fe')` against `(125, '0x2e2')`). [dialog-dedupe-output](/tasks/dialog-dedupe-output.md) removes the copies from the output; this task stops translating them.

There is precedent in the same function: `C.reads_reg_from(self, chunk, off, k, stack)` drops the OTHER register from the seed when the dialog never reads it.

## Approach
- Work out, per entry point, whether the dialog reads anything the call stack provides (caller locals, return addresses it branches on); if not, key it without `stack` (and without `gname` entries it never reads). Conservative: when unsure, keep the stack in the key.
- After [translation-dialog-cache](/tasks/translation-dialog-cache.md) merges: its cache key is built from this queue key, so change it once, on top of the cache.
- Names scenarios use stay valid, as in dialog-dedupe-output.
- Commit after each step that works, so a capped or stopped session resumes from it.

## Done when
- DS1 and DS2 full Stage A: number of dialog jobs, `script-dialogs` phase time (`tools/build_times.py`) and output size before/after in the Result.
- Output identical to dialog-dedupe-output's (same set of distinct dialogs, byte-identical apart from names and headers).
- Both suites pass (or fail only as main's baseline does).
