---
type: task
title: 'Area art as png sources'
description: 'Plaintext-pipeline step 2b: Stage A writes each area''s tiles, door tiles, minimap and search map as png + the WED spec in the area yaml; Stage B compiles TIS/WED/MOS/SR/HT/LM.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/plaintext-areas.md]
touches: [tools/rgn2area.py, tools/plain/areasrc.py, tools/build_game.py]
tags: [pipeline]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:45:00Z
---

# Area art as png sources

## Goal
An area's look can be repainted in an image editor: `work/ds1/src/areas/<AREA>.png` (tilemap canvas, 8-bit with the region palette), `<AREA>_doors.png` (closed door tiles), `<AREA>_mini.png`, `<AREA>_sr.png`, with the WED spec (tile size, secondary tiles, door tile lists, cell doors) in the area yaml.

## Context
[Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md); `rgn2area.convert` and `add_cell_doors` write the binaries today; the ARE part is already a source (`tools/plain/areasrc.py`).

## Approach
Write the png files with the standard library (zlib, 8-bit palette PNG) to avoid a Pillow dependency, or check whether one is already in the venv. Cell doors are found after the WED/SR are first written, so the WED spec goes into the yaml only at dump time.

## Done when
The build reproduces byte-identical TIS/WED/MOS/SR/HT/LM files from the sources (compare against a build before the change) and all scenarios pass.

## Depends on
- [Areas, actors and exits as plaintext sources](/tasks/plaintext-areas.md)
