---
type: task
title: 'DS2 objects with no OJFF: script-made creatures and placed effects'
description: 'DS2 scripts create objects 281, 412, 440, 552, 1001, 1016, 2205, 3340, 4411, 5043 and place effects 3454, 6748, 8009 that OBJEX.GFF has no OJFF for; find what they are.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/actors.py, tools/sprites.py, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 objects with no OJFF

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). The DS2 build (`build_game.translate_game`) reports `280 script-created creatures (no OJFF: [281, 412, 440, 552, 1001, 1016, 2205, 3340, 4411, 5043])` and `6 placed effects (no OJFF: [3454, 6748, 8009])`; the effects get no BAM (the build skips them instead of failing), the creatures no CRE.

**Result (2026-12-03):** none of the 13 has art anywhere in DS2's data (no OJFF, placement or monster record), so they stay out of the build. What DSUN does with them moved to [ds2-no-ojff-exe-check](/tasks/ds2-no-ojff-exe-check.md).

## Do
- Find the CLONE/TRANSFORM/PLACE_OBJECT calls that name them (grep the DS2 disassembly) and what DS2 DSUN.EXE draws for an id with no OJFF (another resource, a computed id, or dead code).
- Build them from where the art really is, or document why they stay out.

## Findings (agent, 2026-12-03)

The DS2 GPL was dumped with `tools/gpl.py GPLDATA.GFF -o <dir>`, and the dump was grepped for the 13 ids. Every one is a real object reference, not a computed id, and none is dead code. Each sits in an ordinary branch of a region or global script:

| id | GPL use | DS2 data |
|---:|---|---|
| 281 | CLONE gpl058 @129, gpl074 @101e (then SET_ALLEGIANCE, HUNT, TELEPORT) | none |
| 412 | CLONE x3 gpl187 @5ed..609 | none |
| 440 | CLONE gpl074 @11ea; HUNT gpl097, TAKE gpl111, SET_ALLEGIANCE gpl112 | none |
| 552 | CLONE gpl244 @aaf (then HUNT, GO, INLOS trigger) | none |
| 4411 | CLONE gpl097 @283 | none |
| 5043 | CLONE x3 gpl079 @d50..d76 | none |
| 1001 | TRANSFORM 1338 -> 1001, gpl163 @12f3 | RDFF only: item record "Bed" |
| 1016 | TRANSFORM gname[7] -> 1016, gpl058 @169 | none |
| 2205 | TRANSFORM gpl029 @18f, gpl238 @bad | none |
| 3340 | TRANSFORM 560 -> 3340, gpl001 @651/@1038, gpl002 @1f4d (then GETXY(3340) places a CLONE of 51) | RDFF only: nameless item record |
| 3454 | PLACE_OBJECT gpl222 @91e/@13f0 (Galinix's incantation) | none |
| 6748 | PLACE_OBJECT gpl094 @e49 (in a loop, before a CLONE) | none |
| 8009 | PLACE_OBJECT gpl303 @c | RDFF only: nameless item record |

Where the art could be (checked, all negative):
- OBJEX.GFF has no OJFF for any of them. They are holes in the numbering (e.g. 280, then 286). 54 DS2 RDFF ids have no OJFF; 1001, 3340 and 8009 are among them.
- No region ETAB (RGN*.GFF) places any of them. DARKSAVE/DARKRUN hold one empty ETME each. RESOURCE.GFF and GPLDATA.GFF chunks that share the numbers (DATA 281/1001, GPL 281) belong to other namespaces.
- `extract/ds2/records` (monsters.json, item_records.json) has no monster record for any of them.
- A BMP chunk shares the number for 9 of them, but an OJFF's bmp_id does not normally equal the OJFF id (e.g. OJFF 280 -> BMP 2578). The 725 BMPs that no OJFF references can't be assigned to these ids without the engine.

So the shipped DS2 data has no sprite for them. The build cannot make their CRE/BAM from the data. It keeps skipping them (CreateCreature / CreateVisualEffect of a missing resref logs and does nothing in GemRB). The comments in `build_game.py` now name this task.

Still open, filed as [ds2-no-ojff-exe-check](/tasks/ds2-no-ojff-exe-check.md): what DSUN.EXE does for a CLONE/TRANSFORM/PLACE_OBJECT id with no OJFF. The translator's TRANSFORM writes `DestroySelf()` on the source, so in GemRB 1338 and 560 vanish with nothing in their place. 3340's GETXY then reads nothing, and the CLONE of 51 lands at the caller. Whether DSUN also removes the source needs the EXE (no disassembler on this PC, see [ds2-creature-spells](/tasks/ds2-creature-spells.md)).

**Answer (2026-12-10, [ds2-no-ojff-exe-check](/tasks/ds2-no-ojff-exe-check.md)):** DSUN.EXE creates nothing for an id with no OJFF, and TRANSFORM removes its source anyway, so the translation already matches. The object creator (resident 0x27121) asks its slot allocator (0x27eff), which calls `load_resource('OJFF', id)`. On a miss the allocator fills the slot with 0xFF and returns -1, and the creator returns -1. TRANSFORM (seg 35 cs:0x17b1) removes the source (0x275bb) before it creates the new object, and on -1 it leaves OTHER unchanged. CLONE (seg 19 cs:0x0bed) returns 0, so the success count stays 0. PLACE_OBJECT (seg 37 cs:0x1073) skips its draw. GETXY of an object that isn't there (0x22ce6) leaves gname[1]/[2] unchanged, so the CLONE of 51 after `GETXY(3340)` uses the cell the handler started with.
