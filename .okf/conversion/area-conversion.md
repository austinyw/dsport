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
- **New-game start**: the EXE sets region, x, y with three `C7 06` word stores on a new game. DS1: `DS:117C/117E/1180` = region 42, (488, 152) (DSUN.EXE file offset 0x1A794); DS2: `DS:140C/140E/1410` = region 50 (0x32), (1192, 1496) (file offset 0x1CD71). `START_REGION`/`START_PX` in `build_game.py` / `build_ds2.py`, converted by `rgn2area.to_area` into `game.yaml`, which Stage B turns into `startpos.2da`, `startare.2da` and the base `.gam` (both games share GameType `darksun`; scenario `ds2_new_game`).
- **Area scripts**: each region's MAS init is symbolically run into a guarded BAF area script (`tools/translate/bafbuild.py`, one block per path). Guard: `!Global("DS_AREA","GLOBAL",1000+rid)` with `AreaCheckObject`, so init runs once per party entry. A guard is needed because OnCreation fires for master areas that stay loaded without a party, so it is not a party-entered signal ([GemRB script execution](/engine/gemrb-script-execution.md)). Persisting `DS_AREA` in `.gam` skips re-running init when loading a save inside an area, which matches DS1/DS2 (`DSUN.EXE` saves the trigger table and skips `region_enter_scripts` on save load; verified 2026-11-28). Scripts are compiled in the build ([BAF compiler](/pipeline/baf-compiler.md)) and set as ARE scripts (area script field 0x94, region script 0x7C in `ie/formats.py`). All 32 regions compile ([Translator internals](/translation/translator-internals.md)).
- **Move-tile and move-box triggers** from the init become ARE proximity regions with `<AREA><nn>` handler scripts.
- **USE/LOOK on non-actor objects** become info points over their sprites ([Object triggers](/translation/object-triggers.md)).
- Untranslated init paths go to `todo/todo_rgnXX.txt`. Scenario: `area_init`.
- **Doors** ([Dark Sun data formats](/reference/dark-sun-data-formats.md), Doors; `tools/doors.py`): doors that are no actor are left out of the baked background and drawn twice, open into the primary TIS grid and closed into extra tiles appended after it. A door group (door + other leaf) owns the 64-px tiles that change when it alone closes; those tilemap entries get the closed tile as secondary, and the WED gets one door `DOOR<lowest oid>` per group with `closed` = 1 (GemRB shows the secondary tile while closed) and no door polygons (their offset points past the wall polygons, as `WEDImporter::GetDoorPolygonCount` expects). DS1: 71 groups in 9 areas, 553 door tiles, no tile shared by two groups. The minimap shows doors as the region loads them. Doors are drawn on top of other baked objects (no y-order). Without an ARE door GemRB keeps the primary (open) tiles. Check offline: compose WED+TIS with secondary tiles (scratch `wedcheck.py`, 2026-11-26).
- **ARE doors** (`rgn2area.are_door`, `ie/formats.Area.doors`, 0xC8-byte records): one per door group, script name `DR<lowest oid>` (not `DS`: a door leaf may also be an actor `DS<oid>`; scripts address it; `Ctx.door(oid)` maps either leaf to it), WED id `DOOR<oid>`. Flags: open unless DS closed/locked; DS stuck or secret (0x0C: won't move when used, `6BB8:0D13`) → `DOOR_LOCKED` with lock difficulty 100 (unpickable); DS locked alone (0x02, 19 door pairs in D1RG26/27/29; task skill-checks 2026-11-29) → `DOOR_LOCKED` with lock difficulty `doors.LOCK_DIFF` (25, pickable via GemRB's native `PickLock`; `DoorRef.stuck` covers `0x0E` so `SET_DOOR` scripts still `Unlock` + `OpenDoor`). Closed impeded cells = the search-map cells whose SR sample point lies in the door's GMAP cells (`search_cells`, same sampling as SR); open impeded = the hinge's. Polygons: bounding box of the leaves' open/closed frames. Use points: the cells either side of the middle cell. Areas use `area_type = 0x8 | 0x80` (`AT_CITY | AT_CAN_REST_INDOORS`, no `AT_OUTDOOR`, because `AREImporter` forces `DOOR_TRANSPARENT` on every door in outdoor areas); doors whose GMAP cells lack `GM_LOS` (barred gates) get `DOOR_TRANSPARENT` explicitly, while solid doors block sight while closed.
- GemRB applies a door's impeded cells at load (`AREImporter` calls `SetDoorOpen(IsOpen())` for every door) and on each open/close (`Door::UpdateDoor`); the SR map keeps the cells walkable. `OpenDoor`/`CloseDoor` from a non-actor (area script) act at once; from an actor `OpenDoor` tries the lock first (so translated scripts `Unlock` first). Verified by scenario `door_blocks` (pen gate 2059 blocks while closed, lets the party through when open).
- **Doors that host scripts** (28 leaves registered with TALKTO/ATTACK triggers, e.g. 2151/2152, so `ActorBuilder.candidates` makes them actors): they are ARE doors too (85 groups in all) and keep an actor `DS<oid>` for their dialogs and handlers, with a 1x1 transparent sprite (`ActorBuilder.invisible`) and a permanent `Stat:SetStat` (0x13E) effect IE_DONOTJUMP = DNJ_UNHINDERED in the CRE, so the actor standing in the doorway does not block the search map (`Actor::BlocksSearchMap`). Its feet circle stays clickable (dialogs); the door polygon gets GemRB's door click.
- **Stuck doors** (written locked) carry `DOOR_LOCKEDINFOTEXT` (0x8000) and the strref of "The door won't open." at 0x98 (`build_game`), which GemRB's `ToggleDoor` shows instead of its own "locked" text, as DS1 does. Scenario `door_stuck` (the text is checked on its screenshot; the harness cannot read the message window).
- **Cell doors** (`rgn2area.add_cell_doors`, from `Ctx.cell_door` / `Ctx.cell_sight`): every GMAP cell a script BLOCK/UNBLOCK_CELLs (and that is no toggle-door cell) gets a hidden ARE door `C<rid><x><y>` (hex; flags DOOR_HIDDEN: never hit-tested or outlined) with that cell's search-map cells as closed impeded cells, a WED entry without tiles, and initial state from the GMAP: blocked at load = closed, and its SR cells are rewritten walkable (opening clears only door bits; GemRB keeps the SR terrain bits). Paired `BLOCK/UNBLOCK_SIGHT` (REQUEST 12/13; 100% of DS1's 34 calls are paired with REQUEST 10/11 on the same cells) are absorbed by the same cell door: cells with `GM_LOS` or script sight calls omit `DOOR_TRANSPARENT` (so closed paints `DOOR_OPAQUE | DOOR_IMPASSABLE`, blocking LOS and fog of war, and opening lifts fog), while cells without sight blocking get `DOOR_TRANSPARENT`. Unpaired sight-only calls (e.g. DS2 curtains) stay TODO because GemRB's `Door::UpdateDoor` cannot set `DOOR_OPAQUE` without `DOOR_IMPASSABLE` and has no other non-actor `PaintSearchMap` path. The build adds cell doors after translation and rewrites WED + SR.BMP. Scenarios: `cell_door`, `cell_sight`.
- **Exits outside the crop** (2026-11-26): a travel box outside the area's crop clamps to a zero-size line on its edge, and GemRB asserts on the empty bounding box (`Polygon.cpp` line 40, crashed D1RG04 on load); `build_game` keeps at least one DS cell (16 x SCALE px) of every exit inside the area.
- **Scripted exits** (2026-11-27): exits are travel regions without a destination whose script is the DS handler (GemRB `Map::UseExit` runs it once the party is gathered); the `Exxx_yyy` entrances stay for reference. Details: [Translator internals](/translation/translator-internals.md).
- **Wall occlusion polygons** (2026-11-29, `rgn2area.wall_polygons`, `plain/areasrc.py`, `ie/formats.write_wed`): DS1 GMAP wall sprites on tile row `cy` draw over actors with `y < (cy+1)*16` and under those at or below that line (`draw_objects_and_walls`). Adjacent walls on the same row share that baseline, so each row's opaque wall pixels are merged into connected components, traced into CCW outer loops, simplified with closed Ramer-Douglas-Peucker (`eps=1.0` DS px), and stored in `<AREA>.yaml` as `wed_walls: [[base_y, [[x, y], ...]], ...]`. Stage B writes them into the WED with `WF_HOVER` (baseline `[min_x, base_y] -> [max_x, base_y]` as `pts[:2]`, outline as `pts[2:]`). DS1 produces 5,162 wall polygons (58,770 vertices, max 635 in D1RG0F) across the 32 areas. Scenario: `wall_occlusion`.
