---
type: task
title: 'Suite gate: a branch that adds a tools/ build module can never match its receipt'
description: 'receipt.check computes the in-scope tools modules from the main checkout''s files, so a new module the branch''s build imports is out of scope at finish but in scope in the worktree receipt: the receipt is always stale.'
status: draft
task_state: proposed
parent: pc-voice-female-import
priority: 3
size: S
touches: [tools/receipt.py, tools/buildstamp.py]
tags: [workflow, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T02:00:00Z
---

# Receipt key and new tools modules

## Goal
`session.py finish` accepts a fresh suite receipt of a branch that adds a new `tools/*.py` module imported by the build.

## Context
- `receipt.write` (in the worktree) keys the receipt with `buildstamp.build_modules()`, which parses the worktree's `tools/build_game.py` / `build_ds2.py` imports. `receipt.check` (run by `session.py finish` in the main checkout) calls `key(rev, ...)` with `build_modules()` of the main checkout, whose build entry points do not import the new module yet. The new file is in scope on one side only, so the keys never match: "the suite receipt ... is stale" right after a full run.
- Hit by [pc-voice-female-import](/tasks/pc-voice-female-import.md) with a new `tools/voices.py`; that task folded the code into `build_game.py` to get past the gate (2 extra suite runs).

## Approach
1. In `check` (and `touched_games`), compute the modules from `rev`'s tree: parse the entry points with `git show rev:path` instead of reading `paths.CHECKOUT` (a `build_modules(reader=...)` hook), or key over the union of main's and rev's module sets on both sides.
2. Add a case to `receipt.py --selftest`: a branch adds `tools/newmod.py` imported by `build_game.py`; a receipt written in its worktree passes `check`.

## Done when
The selftest case passes, and a branch that adds a build module finishes with one suite run.
