---
type: task
title: 'BLOCK/UNBLOCK_CELL on other cells'
description: 'Cell blocks that are not a toggle door (8 BLOCK_CELL, 50 UNBLOCK_CELL TODOs) need a search-map mechanism, e.g. invisible ARE doors with impeded cells only.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/door-toggle-and-cells.md]
touches: [tools/translate/actions.py, tools/rgn2area.py, tools/translate/driver.py]
tags: [doors, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# BLOCK/UNBLOCK_CELL on other cells

## Goal
Translate the remaining REQUEST 10/11 (BLOCK_CELL/UNBLOCK_CELL) and 12/13 (sight) calls, which block or free map cells that belong to no toggle door (e.g. G00503A3 frees cells 44-46,23 in region 2A; G0050304 cells 20-22,36; DS2639 a run of cells 36-39,6-7).

## Context
- [Translator internals](/translation/translator-internals.md) (Doors): toggle-door cell calls are already absorbed.
- GemRB has no action that edits the search map. Idea: collect, per region, the cells scripts block/unblock; group adjacent cells into invisible ARE doors (no WED tiles: a WED door entry with no tiles, impeded cells only, not selectable) named `DC<region><n>`, initial state from the GMAP; BLOCK → CloseDoor, UNBLOCK → OpenDoor. Check that GemRB tolerates a door with zero tiles and no polygon (or give it a tiny polygon and flag it hidden).
- Cells blocked in the GMAP at load that a script unblocks start closed; cells free at load that a script blocks start open.

## Done when
The TODO counts for BLOCK/UNBLOCK_CELL drop to computed cells, and a scenario shows a script-unblocked cell becoming walkable.

## Depends on
- [Door toggles and cells](/tasks/door-toggle-and-cells.md)
