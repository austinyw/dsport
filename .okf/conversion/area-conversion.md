---
type: architecture
title: "Area conversion"
description: "Converting Dark Sun regions to GemRB areas: maps, exits, area scripts, proximity regions and info points."
status: draft
tags: [areas, are, regions]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-b6762d7d33b3896a37cdd6eb36f423920079d7d5
    resource: git:b6762d7d33b3896a37cdd6eb36f423920079d7d5
    last_modified: 2026-11-23T22:21:00Z
  - id: git-69ba504570c6882d7ad8024e4d8d74edde134435
    resource: git:69ba504570c6882d7ad8024e4d8d74edde134435
    last_modified: 2026-11-23T22:28:18Z
  - id: git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    resource: git:3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    last_modified: 2026-11-23T22:28:49Z
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
---

# Area conversion

- `tools/region.py`, `rgn2area.py`, `exits.py`: region-to-ARE conversion, search maps from GMAP, and exit extraction (`terrain.2da`).
- **Area scripts**: each region's MAS init is symbolically run into a guarded BAF area script (`tools/translate/bafbuild.py`, one block per path). Guard: `!Global("DS_AREA","GLOBAL",1000+rid)` with `AreaCheckObject`, so init runs once per party entry. A guard is needed because OnCreation fires for master areas that stay loaded without a party, so it is not a party-entered signal ([GemRB script execution](/engine/gemrb-script-execution.md)). Scripts are compiled in the build ([BAF compiler](/pipeline/baf-compiler.md)) and set as ARE scripts (area script field 0x94, region script 0x7C in `ie/formats.py`). All 32 regions compile ([Translator internals](/translation/translator-internals.md)).
- **Move-tile and move-box triggers** from the init become ARE proximity regions with `<AREA><nn>` handler scripts.
- **USE/LOOK on non-actor objects** become info points over their sprites ([Object triggers](/translation/object-triggers.md)).
- Untranslated init paths go to `todo/todo_rgnXX.txt`. Scenario: `area_init`.
- **Doors** ([Dark Sun data formats](/reference/dark-sun-data-formats.md), Doors; `tools/doors.py`): doors that are no actor are left out of the baked background and drawn twice, open into the primary TIS grid and closed into extra tiles appended after it. A door group (door + other leaf) owns the 64-px tiles that change when it alone closes; those tilemap entries get the closed tile as secondary, and the WED gets one door `DOOR<lowest oid>` per group with `closed` = 1 (GemRB shows the secondary tile while closed) and no door polygons (their offset points past the wall polygons, as `WEDImporter::GetDoorPolygonCount` expects). DS1: 71 groups in 9 areas, 553 door tiles, no tile shared by two groups. The minimap shows doors as the region loads them. Doors are drawn on top of other baked objects (no y-order). Without an ARE door GemRB keeps the primary (open) tiles. Check offline: compose WED+TIS with secondary tiles (scratch `wedcheck.py`, 2026-11-26).
