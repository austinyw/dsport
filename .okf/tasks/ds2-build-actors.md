---
type: task
title: 'DS2 build: parse DS2 creature records and place DS2 actors'
description: 'DS2 monsters.json is read with the DS1 combat layout and is garbage; parse the DS2 (1,2,49)+(3,3,66) creature records, then run ActorBuilder in build_ds2.py and write its avatars rows.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/vendor/ds1_parsers.py, tools/actors.py, tools/build_ds2.py, tools/dump_records.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: parse DS2 creature records and place DS2 actors

**Opened (agent, 2026-12-03):** split from [ds2-build-actors-items](/tasks/ds2-build-actors-items.md), which did the DS2 items (`items.base_types`, `parse_ds2_item_records`, `build_ds2.py` writes the ITMs, piles and `bin/dialog.tlk`).

## Found
- `extract/ds2/records/monsters.json` (141 entries) comes from `ds1_parsers.parse_monsters`, which reads DS1's 58-byte combat block: on DS2 the names are cut ("'s Sword", "ad Giant", "arrasque") and every stat is shifted. DS2 creatures are `(1,2,49)` combat + `(3,3,66)` charrec (ref/opends `docs/reference/object-formats.md` section 2 has both DS2 layouts; THAC0 is combat+22 in DS2).
- `carried_items` also reads the DS1 21-byte item record; DS2 item records are 23 bytes (`parse_ds2_item_records` has the layout).
- `ActorBuilder` also reads DS1 things: `creature_spells.CastRules()` (DS1 DSUN.EXE spell sets), `actors.trigger_ids` over GPLDATA, `rules`/`spells` tables. Check each for DS2.

## Do
- A DS2 creature parser in `ds1_parsers` (same output keys as `parse_monsters`), picked by `dump_records.py` for DS2; regenerate `extract/ds2/records/monsters.json`. DS1 `monsters.json` must stay identical.
- In `build_ds2.py`: `ActorBuilder(g, DS2_RECORDS, bino, strref, avatars)`, `ab.candidates(Region(g, r))` per region (exclude those ids from the piles, as build_game.extract does), `ab.add_to_area(area)`, and write the avatars rows as build_game.extract does (main had an uncommitted change on 2026-12-03 moving them to `bin/avatars-ds.rows`, no header, which Stage B appends to the demo's avatars.2da: follow whatever build_game does once that is committed).

## Done when
`build_ds2.py` writes DS2 actors into the area sources with sane names and stats, and DS1 records/builds are unchanged.
