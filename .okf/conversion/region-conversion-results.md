---
type: report
title: "Region conversion results"
description: "What Phases 0 and 1 produced (decoding, 32 areas, actors, exits) and the known gaps."
status: draft
tags: [areas, phase-1, results]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §3 (removed; content moved here)"
---

# Region conversion results

How it works: [Area conversion](/conversion/area-conversion.md), [Actor conversion](/conversion/actor-conversion.md).

- All DS1 and DS2 images decode (0 failures), plus VOC → WAV. DS1 GPL disassembles 250/250 (DS2 258/350: [task](/tasks/ds2-gpl-disassembly.md)). Records → JSON.
- 32 DS1 regions → GemRB areas `D1RG<hex>`: 3x scale, cropped to the used bounds; walls and scenery baked into the background; search map from GMAP (terrain.2da: 1 walk, 2 blocked/see-through, 3 walk/opaque, 0 blocked).
- 244 actor types: CRE patched from demo `rabbit.cre`, type-3 BAMs `Dnnnn[G1|G1E]`, anim IDs 0x7000+, script name `DS<oid>`.
- 50 exits from MAS move triggers whose handler does `TELEPORT(32766, region, x, y)`: travel region + `Exxx_yyy` entrance. Click-verified. Since 2026-11-27 the region runs the handler as its script instead of a fixed destination (side effects and conditions kept; [Translator internals](/translation/translator-internals.md)).
- Verified in GemRB: areas load, walking/pathing/fog work, sprites render, exits work, dialogs start.

## Known gaps (each is a task)
| Gap | Task |
|---|---|
| Doors: done 2026-11-26 (WED/ARE doors, SET_DOOR, arena gate); actor-hosted doors remain | [Doors as IE doors](/tasks/doors-as-ie-doors.md), [Using doors](/tasks/door-use-semantics.md) |
| No wall occlusion polygons | [Wall occlusion](/tasks/wall-occlusion.md) |
| 12 regions had exits behind deeper logic: 30/32 areas reachable since ASK_YES_NO (2026-11-26; `tools/reach.py`); castle 1C/1D wait for the other-object register | [Exits behind logic](/tasks/exits-behind-logic.md) |
| The party is the demo protagonist | [DS1 party and chargen](/tasks/ds1-party-chargen.md) |
| Sprites use PAL 1 colours for the region-tinted (96-111) and palette-cycling (240-252) ranges | [Sprite palettes](/tasks/sprite-palettes.md) |
| The build is 1.2 GB of uncompressed TIS | [Build size](/tasks/build-size.md) |
