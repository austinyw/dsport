---
type: task
title: 'DS2 build: actors and items from the DS2 records'
description: 'Make tools/actors.py and tools/items.py work on DS2: DS2 GPLDATA has no IT1R item base table, so find where DS2 keeps it, then place DS2 actors and item piles in the build_ds2.py areas and write DI<rdff>.ITM.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/items.py, tools/actors.py, tools/build_ds2.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: actors and items from the DS2 records

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md). Its first piece, `tools/build_ds2.py`, writes every DS2 region as an area source into `work/ds2/src` (paths.DS2_SRCDIR), with no actors or items yet.

## Found
- `items.read_it1r(gpldata)` reads `IT1R` from GPLDATA. DS2's GPLDATA has only GFFI, GPL, GPLI, MAS, PORT, TEXT, and RESOURCE.GFF and OBJEX.GFF have no IT1R either. `actors.ActorBuilder` calls `items.converted_ids`, so it fails the same way (KeyError 'IT1R'). The base item table is probably in the DS2 EXE: check the yuan-ti references (`ref/`) and `tools/vendor/ds1_parsers.py` for the DS2 layout before reverse engineering.
- DS2 records are already dumped: `extract/ds2/records/{item_records,items,monsters,spells}.json` (paths.DS2_RECORDS).

## Do
- Give items a DS2 base-type source with the same `BaseType` fields. DS1 output must stay byte-identical (diff a DS1 Stage A before and after).
- In `build_ds2.py`: `ActorBuilder(g, DS2_RECORDS, ...)`, `candidates`/`add_to_area` per region, pickup piles, `items.convert`, and write `bin/dialog.tlk` + the avatars rows (`bin/avatars-ds.rows`, no header: Stage B appends them to the demo's avatars.2da) as build_game.extract does. Share code with build_game.extract rather than copying it.

## Done when
`build_ds2.py` writes DS2 actors into the area sources and DS2 items into bin/override, and a DS1 build is unchanged.
