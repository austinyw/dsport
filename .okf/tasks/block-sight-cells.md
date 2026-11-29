---
type: task
title: 'BLOCK/UNBLOCK_SIGHT on cells'
description: 'REQUEST 12/13 (19 UNBLOCK_SIGHT TODOs) change only line of sight; hidden cell doors cannot do that without blocking movement.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/block-cells-general.md]
touches: [tools/translate/actions.py, tools/translate/driver.py, tools/rgn2area.py, tools/ie/formats.py, tools/build_game.py, tests/scenarios/cell_sight.json, tests/baf/cellsight.baf]
tags: [doors, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# BLOCK/UNBLOCK_SIGHT on cells

## Goal
Result (2026-11-29): done. All 34 DS1 REQUEST 12/13 calls are paired with REQUEST 10/11 on the same cells; cleared `AT_OUTDOOR` (`area_type = 0x8 | 0x80` = `AT_CITY | AT_CAN_REST_INDOORS`) so `AREImporter` no longer forces `DOOR_TRANSPARENT`, added explicit `DOOR_TRANSPARENT` only on doors/cell doors without sight blocking, and absorbed paired REQUEST 12/13 into opaque cell doors (DS1 UNBLOCK_SIGHT TODOs: 18 → 0). Unpaired sight-only calls (e.g. DS2) stay TODO because GemRB's `Door::UpdateDoor` cannot set `DOOR_OPAQUE` without `DOOR_IMPASSABLE` and is the only non-actor caller of `PaintSearchMap`. Scenario `cell_sight` verifies LOS and fog of war lifting (71/71 pass).

Translate REQUEST 12 (BLOCK_SIGHT) and 13 (UNBLOCK_SIGHT): cell (a, b) starts or stops blocking sight (GMAP 0x80), movement unchanged.

## Context
- [Area conversion](/conversion/area-conversion.md) (cell doors): a closed GemRB door sets DOOR_IMPASSABLE, plus DOOR_OPAQUE unless DOOR_TRANSPARENT (which GemRB forces in outdoor areas), so a door cannot block sight alone.
- Options: check where the scripts use it (often paired with UNBLOCK_CELL on the same cells, in which case the cell door already covers both in indoor areas); or a GemRB-side action that repaints the SR sight bit.

## Done when
The UNBLOCK_SIGHT TODOs are mapped or explained; a scenario shows the fog changing.

## Depends on
- [BLOCK/UNBLOCK_CELL on other cells](/tasks/block-cells-general.md)
