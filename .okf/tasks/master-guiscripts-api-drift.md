---
type: task
title: 'GemRB master: our darksun GUIScripts call common-module APIs that changed'
description: 'On a master build (1900789bd) the common GUIScripts no longer match ours: _IsDualClassedDS lacks master''s verbose argument, GUICommon.SetEncumbranceLabels is gone, and the four chargen scenarios time out.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ds-on-gemrb-master.md]
touches: [gemrb/GUIScripts/darksun, tools/rules.py, tests/scenarios/chargen_rules.json]
tags: [gemrb, upstream, compatibility, guiscripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:40:00Z
---

# GemRB master: our darksun GUIScripts call common-module APIs that changed

## Goal
The scenarios below pass on a GemRB master build and still pass on `ship-install`, so the port's GUI keeps working after the next GemRB release.

**Result** (2026-12-03): all 11 listed scenarios pass on a master build (1900789bd install), and the full suite passes on `ship-install` (112/112). `DSCharGenRules.PatchGUICommon()` patches master's `IsDualClassedDetailed` (or 0.9.5's `IsDualClassed`), `GUIINV.py` takes `SetEncumbranceLabels` from `InventoryCommon` or `GUICommon`, `chargen_rules` checks whichever dual-class API exists, and `tools/rules.py` now writes `racetext.2da`, `racedata.2da` and `hpclass.2da`, which master's common scripts read instead of `races.2da`/`classes.2da` (all chargen timeouts were `FinalizePC` failing on the missing HP and racial-save tables). Details: [GemRB reference](/reference/gemrb-reference.md), "Common-GUIScripts drift on master".

## Context
- Found by [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02): full suite on a worktree build made with `DS_GEMRB=D:\Downloads\gemrb\gemrb-build\pr-upstream-fullscreen-window-size-install` (master 1900789bd + one SDLVideo change). `build_game.deploy_guiscripts()` copies the common modules (`GUICommon.py`, `LUCommon.py`, ...) from `DS_GEMRB`, so a master build runs master's common modules under our `darksun/` scripts.
- `TypeError: _IsDualClassedDS() missing 1 required positional argument: 'verbose'` (`GUICommon.py:484` <- `LUCommon.py:173/198`): our replacement for `IsDualClassed` takes a different signature from what master's callers pass. Hits `rule_tables` (step 13) and `chargen_rules` (step 1).
- `AttributeError: module 'GUICommon' has no attribute 'SetEncumbranceLabels'` (`GUICommonWindows.py:191` <- `GUIINV.py:177/216`): our or the demo's `GUIINV.py` calls a function master moved or renamed. Hits `items_inventory`, `fullscreen_toggle`, `widescreen` (opening the inventory).
- `chargen_abilities_skills`, `chargen_clicks`, `chargen_hub`, `chargen_race_class`, `custom_party_chargen` end on `timeout`, `custom_party` exits with code 1: not yet looked at, likely the same drift (read each run's `run.log` for a Python traceback).
- Keep 0.9.5 working: prefer code that works with both module versions (check for the attribute or accept both signatures), not a fork of master's modules.

## Done when
These scenarios pass on a master build and on `ship-install`, or each remaining failure has its own task.
