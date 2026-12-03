---
type: task
title: 'GemRB master: save_fixture and load_game crash right after the load screen closes'
description: 'On a master build both scenarios die with 0xC0000005 just after "[LoadScreen] close"; find the stack and whether the cause is ours or upstream''s.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ds-on-gemrb-master.md]
touches: [gemrb/GUIScripts/darksun, gemrb/override, tests/scenarios/save_fixture.json, tests/scenarios/load_game.json, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, compatibility, saves]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:40:00Z
---

# GemRB master: save_fixture and load_game crash right after the load screen closes

## Goal
We know why `save_fixture` and `load_game` crash on GemRB master, and either fix our side or file the upstream bug.

**Result (2026-12-03):** a GemRB master bug triggered by our harness: master's `GemRB.SaveGame(None, name)` without the new preview argument calls `SpriteFromPy(nullptr)` and crashes. The scenarios now save through `DSHarness.SaveAs` (passes `GetGamePreview()` on master, falls back on 0.9.5); `save_fixture`, `start_from_save`, `load_game` pass on master, and the full suite on `ship-install` passes 113/114 (`pc_stances` failed twice under load, passed alone: [pc-stances-flaky](/tasks/pc-stances-flaky.md)). Upstream fix filed: [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md). Details in [GemRB reference](/reference/gemrb-reference.md), "Running on GemRB master".

## Context
- Found by [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02) on a worktree build against `pr-upstream-fullscreen-window-size-install` (master 1900789bd). Both end with exit code 3221225477 (0xC0000005); the last `run.log` lines are `Found 'cgtable.2da'`, `[DSEscGuard] installed`, `[LoadScreen] close`. `start_from_save` fails only because `save_fixture` made no save.
- The earlier CRE-save assertion (`CREImporter.cpp:2774`, missing `SAVEORDER` in `slottype.2da`) is fixed; this is a different crash.
- No dump is written on the hidden desktop. Run `gemrb.exe` under `cdbX64 -g -c "kn 25; q"` with the run's archived `harness.cfg` (as done for the `clastext` crash, see [GemRB reference](/reference/gemrb-reference.md), "Running on GemRB master"); the master install has `.pdb` files.

## Done when
The cause is in the GemRB reference, and both scenarios pass on master (with ship still passing) or an upstream issue/task is filed.
