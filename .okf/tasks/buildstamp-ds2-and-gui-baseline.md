---
type: task
title: 'Buildstamp: include build_ds2.py and track GUI changes in baseline'
description: 'buildstamp.build_modules misses tools/build_ds2.py (so session.py says BUILD not needed and --ds2 misses edits), and mainbuild.baseline_current ignores gemrb/GUIScripts changes before Stage B finishes.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/buildstamp.py, tools/mainbuild.py]
tags: [workflow, build, audit]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# Buildstamp: include build_ds2.py and track GUI changes in baseline

## Goal
Fix two gaps introduced in `scoped-baseline` (`a2395ad`):
1. `tools/buildstamp.py:24` (`BUILD_ENTRY = 'tools/build_game.py'`) only walks imports of `build_game.py`, missing `tools/build_ds2.py` and any DS2-only module it imports. Currently `'tools/build_ds2.py' in buildstamp.build_modules()` is `False` and `buildstamp.touched_inputs(['tools/build_ds2.py'])` returns `[]`, so `session.py start` falsely prints `BUILD not needed` for tasks touching `tools/build_ds2.py` and `buildstamp.py --ds2` ignores edits to `build_ds2.py`.
2. `tools/mainbuild.py:230-255` (`baseline_key`, `baseline_current`): `baseline_current()` passes `ignore_gui=True` to `buildstamp.stale()`, while `baseline_key()` only hashes `HEAD:tests` and `HEAD:tools/harness.py` (not `HEAD:gemrb/GUIScripts`). After a `gemrb/GUIScripts/`-only merge (before `mainbuild` finishes Stage B and swaps `BUILD_STAMP.json`), `baseline_current()` falsely serves the pre-change baseline as current.

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).
- See [Task workflow](/project/task-workflow.md) (`scoped-baseline`).

## Approach
- In `tools/buildstamp.py`, trace both `tools/build_game.py` and `tools/build_ds2.py` in `build_modules()` (or accept an entry list so DS1/DS2 inputs are accurate and `touched_inputs()` catches both).
- In `tools/mainbuild.py`, include `HEAD:gemrb/GUIScripts` in `baseline_key()` (or drop `ignore_gui=True` in `baseline_current()`).

## Done when
- `buildstamp.touched_inputs(['tools/build_ds2.py'])` returns `['tools/build_ds2.py']`, and `buildstamp.py --ds2` detects edits to `tools/build_ds2.py`.
- A `gemrb/GUIScripts/`-only change invalidates `mainbuild.baseline_current()` immediately, even before Stage B swaps `BUILD_STAMP.json`.

## Depends on
- None

## Result
- Traced both `tools/build_game.py` and `tools/build_ds2.py` in `buildstamp.build_modules(entries=BUILD_ENTRIES)` so `touched_inputs()` and `buildstamp.py --ds2` catch DS2 build edits (`build_ds2.py`, `cdimage_intr.py`, `gamedirs.py`), and dropped `ignore_gui=True` in `mainbuild.baseline_current()` so `gemrb/GUIScripts/`-only edits invalidate main's baseline immediately.
