---
type: task
title: 'DS2 build: parse DS2 creature records and place DS2 actors'
description: 'DS2 monsters.json is read with the DS1 combat layout and is garbage; parse the DS2 (1,2,49)+(3,3,66) creature records, then run ActorBuilder in build_ds2.py and write its avatars rows.'
status: draft
task_state: done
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

## Result (agent, 2026-12-03)
- `ds1_parsers.parse_ds2_monsters` (+ `ds2_carried_items`, 23-byte item records) reads the (1,2,49) combat block and the (3,3,66) charrec in `parse_monsters`' keys; `dump_records.py` picks it for DS2. `extract/ds2/records/monsters.json` regenerated: 340 creatures, full names (Tarrasque, Draxan, Int.Devourer), sane hp/AC/THAC0/classes. `mind` is 2 for all (no DS2 mind byte known), `special_atk`/`special_def` are the low/high bytes of the +14 word, `icon` 0.
- `build_ds2.py` runs ActorBuilder: 206 actor types, 362 actors placed in the 19 areas (pile ids exclude actors), `bin/avatars-ds.rows` (build_game.AVATAR_ROWS), `creatures/names.yaml` + `text/strings.tra` (a fresh TraTable; ds2-build-translator should take it over).
- `ActorBuilder.casts` is None on DS2 (DS1's DSUN.EXE spell sets don't apply): follow-up [ds2-creature-spells](/tasks/ds2-creature-spells.md). DS1 mind byte and DS1 door id ranges still apply to DS2: [ds2-actor-mind-doors](/tasks/ds2-actor-mind-doors.md).
- DS1: `parse_monsters` is untouched; a fresh DS1 dump differs from main's `extract/ds1/records/monsters.json` only by older parser fixes (signed AC on 10 rows, icon/special_def split), so that stored file is stale, not changed by this task (actors.ds_ac already copes).