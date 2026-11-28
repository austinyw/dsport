---
type: task
title: 'BLOCK/UNBLOCK_SIGHT on cells'
description: 'REQUEST 12/13 (19 UNBLOCK_SIGHT TODOs) change only line of sight; hidden cell doors cannot do that without blocking movement.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/block-cells-general.md]
touches: [tools/translate/actions.py, tools/rgn2area.py]
tags: [doors, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# BLOCK/UNBLOCK_SIGHT on cells

## Goal
Translate REQUEST 12 (BLOCK_SIGHT) and 13 (UNBLOCK_SIGHT): cell (a, b) starts or stops blocking sight (GMAP 0x80), movement unchanged.

## Context
- [Area conversion](/conversion/area-conversion.md) (cell doors): a closed GemRB door sets DOOR_IMPASSABLE, plus DOOR_OPAQUE unless DOOR_TRANSPARENT (which GemRB forces in outdoor areas), so a door cannot block sight alone.
- Options: check where the scripts use it (often paired with UNBLOCK_CELL on the same cells, in which case the cell door already covers both in indoor areas); or a GemRB-side action that repaints the SR sight bit.

## Done when
The UNBLOCK_SIGHT TODOs are mapped or explained; a scenario shows the fog changing.

## Depends on
- [BLOCK/UNBLOCK_CELL on other cells](/tasks/block-cells-general.md)
