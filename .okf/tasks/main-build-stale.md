---
type: task
title: 'The game in main''s build/ goes stale after merges'
description: 'Sessions build in their worktrees; session.py finish merges code but never rebuilds dsport/build, and harness runs in main sync new GUIScripts over old game data. The user then plays a mismatched game.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/session.py, tools/build_game.py, tools/harness.py, tools/buildstamp.py]
tags: [workflow, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# The game in main's build/ goes stale after merges

## Goal
The game the user launches from `dsport\build` always matches main, or says loudly that it does not.

Result (2026-12-01): `tools/buildstamp.py` stamps each stage with the blob ids of its inputs; `session.py finish` rebuilds main when the stamp no longer matches (A+B if tools changed, else B; skipped with a WARNING while main's game runs), and `harness.py` refuses a stale build (exit 2, `--stale-ok`). See [Task workflow](/project/task-workflow.md) and [Repository layout](/reference/repository-layout.md).

## Context
- 2026-12-01: `build\ds1` and `darksun-ds1.cfg` were from 2026-11-26 (1024x768, no `DSP<w>` dialog panels) while `build\gui` held GUIScripts synced on 11-29. The new DSDialogUI failed on `SetBackground("DSP1024")` before sizing the message box, and the next `SetText` on it hit an assertion in GemRB's font layout: the user's "click an item, game crashes" (cdb stack: `TextArea::SetText -> UpdateScrollview -> Font -> wassert`). Their fullscreen/ultrawide checks ran on that mismatched game. A full `build_game.py` fixed it.
- Options: `session.py finish` rebuilds main (stage B is enough when `work/ds1/src` exists; stage A when not); or `build_game.py` writes the commit it built into `build/BUILD_COMMIT`, and `harness.py` / a launch helper warn when it differs from HEAD, and the harness stops syncing GUIScripts over a stale build.

## Done when
After a `finish`, launching from main runs a game built from main's HEAD (or warns), with a check that proves it.

## Proof
Worktree build -> `buildstamp.py`: `build fresh`. A GUIScripts edit: stale (stage b) but ignored by the harness check; a `tools/region.py` edit or a new tools file: stale (stage ab), harness exits 2 with the rebuild command, `--stale-ok` runs anyway; reverted: fresh again. Two `rebuild_main` callers took turns on `build/.rebuild.lock`; with GemRB running on the build, a stale rebuild was skipped with the WARNING. 74/74 scenarios pass. The first `finish` after this merge rebuilds main (its build predates stamps, and its cfg still points at the pre-layout folder).
