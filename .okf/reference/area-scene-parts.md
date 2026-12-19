---
type: reference
title: "Area scene parts: the features painted into DS1/DS2 ground art, ranked by use"
description: "Inventory of every feature (cliffs, walls, outcrops, ruins, water, lava, floors) the DS1 and DS2 background tiles draw, grouped into reusable parts with the areas each appears in, ranked by how many areas use it, plus the full part lists of the pilots D1RG09 and D1RG28. Sizes the 3D modeling for the iso area scenes beyond the sprite3d sheets. Regenerate with tools/area_scene_parts.py."
status: draft
tags: [art, areas, reference, area3d, area-scenes]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
sources:
  - id: regions
    resource: "DS1 RGN*.GFF + GPLDATA.GFF WALL, DS2 RGN0*.GFF (paths.DS1_DATA / DS2_DATA)"
    title: "RMAP/MAP tile grids, TILE images, GMAP wall indexes, read on 2026-12-18"
  - id: areas
    resource: "work/ds1/src/areas/*.yaml, work/ds2/src/areas/*.yaml (Stage A)"
    title: "area crops (which region box each area shows)"
---

# Area scene parts (task [area-scene-feature-inventory](/tasks/area-scene-feature-inventory.md))

DS backgrounds are tile art: every feature (cliff, wall, outcrop, pool, building) is painted into 16x16 tiles
of a 128x98 region grid, and in DS1 also into the GPLDATA `WALL` frames GMAP draws over a cell (cliff faces,
wall tops). A modeled BG2-style iso scene per area (the 2026-12-18 area art direction) needs these as 3D parts next to the sprite3d objects and figures. This page lists them.

## How the parts were found
`tools/area_scene_parts.py` (about 10 s; writes `work/area_scene_parts/`):
- **Tiles by image.** Tile ids are per region file (each RGN has its own ~50-250 `TILE`s), so tiles are matched
  across regions and games by an md5 of their palette indexes. One-colour tiles (the black void round a map)
  are their own material.
- **Fill vs feature.** In each region a tile image on >= 0.6 % of the cells (75), or one whose neighbours
  are >= 85 % fill (a ripple variant), is ground fill. Every other cell is a feature cell; its token is
  its DS1 wall image if one is drawn there, else its tile image.
- **Parts.** Feature tokens that are drawn next to each other form one weighted graph over all 51 regions
  (32 DS1 + 19 DS2); its Louvain communities are the **feature parts** (F ids). A cliff's 20-odd edge and face
  tiles sit next to each other far more often than next to an outcrop's, so each community is one kind of
  feature in one tile set; the same tile set reused in another region lands in the same part.
- **Materials.** Fill tiles that touch (8+ times) and have close mean colours (RGB distance <= 48) are one
  **ground material** (M ids); a rare fill variant joins the fill tile it touches most. Materials are joined across regions when they
  share half their images.
- **Areas.** A DS1 area is its region. DS2 areas are sub-map crops (each yaml's `crop`); a whole-region DS2
  area (`D2RGxx`) counts only the cells no sub-map of its region covers, so each cell is in one area. All 173
  area yamls are covered: 167 have a row below; the 6 whole-region areas their sub-maps cover completely
  (D2RG39, D2RG3A, D2RG3B, D2RG3E, D2RG41, D2RG45) have no cell of their own, so their parts are the rows of
  their sub-maps (D239xx, D23Axx, ...).
- **Names** are by eye from the contact sheets (`work/area_scene_parts/sheets/`, the part bright and the rest
  dimmed), kept in `tools/area_scene_parts_names.json` keyed by each part's most used image, so a rerun keeps
  them. A sample crop per part is `work/area_scene_parts/crops/<id>.png`; `parts.json` there has each part's
  areas with cell counts, instance count and sample box (region, px).

## Reading the numbers
- **cells** = 16x16 DS cells (48x48 px in the 3x port areas). **areas** = areas showing at least one cell.
- Tile sets are per region in DS1 almost always (a DS1 part usually spans 1-4 regions); DS2 reuses its cave,
  mine and dungeon sets widely, which is why the top DS2 parts reach 10-54 areas.
- Parts follow DS's tile sets, not object kinds: the same thing drawn with two tile sets (e.g. the DS1 and DS2
  pale outcrops, F007 and F054) is two parts; a modeler can share one model across them. Groups worth one
  model each: **cliffs** (F009, F010, F026, F029, F002, F048, F050), **outcrops and ridges** (F007, F017, F025,
  F054, F030), **city walls** (F042, F044, F045, F047, F040, F027), **cave rims** (F005, F014, F021, F022,
  F032), **dungeon walls** (F000, F004, F013, F060), **water/lava** (F024, F028, F031, F033, F077, M001, M028,
  M036, M047), **buildings** (F046, F053, F057, F067).
- Not to model: F001 (placeholder tiles outside the playable map), M000/M008/M009 (flat dark fill).
- Objects (cacti, doors, furniture, statues) are not here: they are ETAB placements, covered by the sprite3d
  sheets.

## The pilots, in words (tables below have the numbers)
- **D1RG09** (exterior, 2 parts + 2 materials, all shared with D1RG0A, D1RG12, D1RG14): the mauve **mesa cliff
  face** F009 (drawn by the DS1 wall overlays round every mesa, 2627 cells), the **mesa top** M023, the **pale
  rock outcrop clusters** F007 (low rubble mounds in diagonal chains on the flats) and the **pink rippled sand**
  M016 with its dark pebble variants. Its cacti are objects. Modeling these four covers D1RG0A, D1RG12 and
  D1RG14 too (D1RG12 adds the oasis pool F028).
- **D1RG28** (city, 1 part + 3 materials, none used elsewhere): the **red brick wall** F042 (south faces with
  the wall-mounted red and green lamps and the vine crest along the top; the largest run is one wall strip),
  the **brick wall tops** M065 (the flat red mass between corridors), the **pink flagstone floor** M069 (with
  the dead-vine tangles drawn as floor variants) and the **olive earth path** M079 (the wide avenues and the
  winding vine-edged paths). The pilot needs one modular wall kit (face, crest, lamp, corner, end) plus three
  floor textures.

<!-- generated by tools/area_scene_parts.py --md: edit the script or the names file, not below -->

## Feature parts (115, ranked by areas)

| id | part | areas | cells | games | areas (most cells first) |
|---|---|---|---|---|---|
| F000 | dungeon stone-block walls and dark red rubble (mines, temple tunnels, volcano, UnderTyr) | 54 | 9433 | ds2 | D2RG3F, D24501, D24500, D23E02, D23E01, D23E00, D2RG3D, D23902 (+46) |
| F001 | out-of-map placeholder tiles (blue text pattern on black; no model) | 11 | 769 | ds2 | D23A01, D23A12, D23400, D23A07, D23A11, D23A04, D23A02, D23A08 (+3) |
| F002 | ochre sandstone cliff edge with lilac scree | 9 | 2596 | ds2 | D24101, D24102, D24100, D24108, D24109, D24106, D24104, D24103 (+1) |
| F003 | jungle ruins: overgrown cobblestone and dense foliage | 8 | 2812 | ds2 | D20106, D24400, D2RG37, D20104, D20107, D20103, D20110, D20105 |
| F004 | crypt walls: mossy stone and rotten brick | 8 | 1068 | ds2 | D24301, D24306, D24308, D24307, D24300, D24303, D24304, D24302 |
| F005 | purple cavern rock rim | 7 | 1423 | ds2 | D23C04, D2RG3C, D23C01, D23C00, D23C02, D23C05, D23C03 |
| F006 | mine timber: plank walkways and beams, coal heaps | 6 | 731 | ds2 | D24500, D23E02, D2RG3D, D23E01, D23E00, D23D00 |
| F007 | pale rock outcrop clusters (low rubble mounds) | 5 | 2227 | ds1 | D1RG09, D1RG0A, D1RG14, D1RG0B, D1RG12 |
| F008 | root-bound earth mound | 5 | 483 | ds2 | D20107, D20110, D20109, D20105, D20106 |
| F009 | mauve mesa cliff face (DS1 wall overlays) | 4 | 10641 | ds1 | D1RG0A, D1RG09, D1RG14, D1RG12 |
| F010 | ochre sandstone mesa cliff (DS1 wall overlays) | 4 | 7531 | ds1 | D1RG04, D1RG05, D1RG03, D1RG02 |
| F011 | salt flat patches with ochre rim | 4 | 2352 | ds1 | D1RG02, D1RG05, D1RG03, D1RG04 |
| F012 | snow-rimmed earth ledge over cloud | 4 | 1526 | ds2 | D24200, D24203, D24202, D24201 |
| F013 | grey masonry interior walls, broken in places | 4 | 897 | ds2 | D23302, D23300, D2RG33, D23301 |
| F014 | dark red cave rock rim with root fringe | 4 | 405 | ds2 | D24107, D24105, D24101, D24103 |
| F015 | grey stone interior wall trim with pink cap | 4 | 64 | ds2 | D23301, D23302, D23300, D2RG33 |
| F017 | pale stone ridges (rock strata streaks) | 3 | 3050 | ds1 | D1RG22, D1RG23, D1RG21 |
| F018 | green temple walls with bronze pipes and eye ornaments | 3 | 2967 | ds1 | D1RG2D, D1RG2C, D1RG0E |
| F019 | white paved causeway | 3 | 2464 | ds1 | D1RG22, D1RG21, D1RG23 |
| F020 | golden dune patch | 3 | 706 | ds1 | D1RG05, D1RG02, D1RG04 |
| F021 | chasm edge with orange root fringe | 3 | 406 | ds2 | D24201, D24202, D24203 |
| F022 | pit edge with root fringe (forest) | 3 | 366 | ds2 | D20102, D20100, D20101 |
| F023 | wooden frame / plank ledge | 3 | 254 | ds2 | D24101, D24102, D24100 |
| F024 | lava channels in dark basalt | 2 | 5716 | ds1 | D1RG06, D1RG1B |
| F025 | rose crystal rock ridge | 2 | 5553 | ds1 | D1RG0F, D1RG1F |
| F026 | red-orange rock cliff mass | 2 | 4488 | ds1 | D1RG07, D1RG08 |
| F027 | dark city building walls with sand doorsteps | 2 | 2726 | ds1 | D1RG1C, D1RG1D |
| F028 | green oasis pool with grey rock rim | 2 | 1804 | ds1 | D1RG12, D1RG21 |
| F029 | red rock cliff ledge | 2 | 1621 | ds1 | D1RG07, D1RG08 |
| F030 | cracked rock dome / boulder mound | 2 | 1095 | ds2 | D24401, D2RG44 |
| F031 | molten cracks in red rock | 2 | 841 | ds1 | D1RG07, D1RG08 |
| F032 | dark blue cave wall | 2 | 567 | ds2 | D23A00, D23A03 |
| F033 | water basin / fountain with sand rim | 2 | 401 | ds1 | D1RG22, D1RG23 |
| F034 | grey stone wall edge strip | 2 | 176 | ds2 | D23E00, D23E02 |
| F035 | grey stone wall edge strip (short) | 2 | 57 | ds2 | D2RG3D, D23D00 |
| F036 | grey stone wall corner | 2 | 30 | ds2 | D2RG3D, D23D00 |
| F040 | ruined stone walls with pale paved paths | 1 | 3330 | ds1 | D1RG0B |
| F041 | green-tiled wall strip with sandstone cap | 1 | 2729 | ds1 | D1RG2B |
| F042 | red brick wall with lamps and vine-crested top | 1 | 2445 | ds1 | D1RG28 |
| F043 | green paved walkway with orange curbs and metal crossings | 1 | 1955 | ds1 | D1RG26 |
| F044 | brick wall with pillars | 1 | 1941 | ds1 | D1RG29 |
| F045 | brick walls with lit torches and pink rubble | 1 | 1921 | ds1 | D1RG1F |
| F046 | checkered stepped pyramid roof | 1 | 1490 | ds1 | D1RG22 |
| F047 | fortress brick walls with gold rubble | 1 | 1489 | ds1 | D1RG03 |
| F048 | olive rock wall face with golden crest | 1 | 1474 | ds1 | D1RG0E |
| F049 | building interior in a stone frame | 1 | 1265 | ds1 | D1RG27 |
| F050 | sandstone ridge strip | 1 | 1143 | ds1 | D1RG1E |
| F051 | dark red rock mass | 1 | 1135 | ds1 | D1RG1D |
| F052 | stone walls with water channels | 1 | 1074 | ds1 | D1RG0D |
| F053 | ornate temple facade with lit braziers | 1 | 963 | ds1 | D1RG1A |
| F054 | pale rock outcrop (DS2 desert) | 1 | 927 | ds2 | D23B07 |
| F055 | green-tiled crypt courtyard with pillar bases | 1 | 890 | ds2 | D24305 |
| F056 | pink rock rim round a dark crater | 1 | 794 | ds1 | D1RG21 |
| F057 | red building facade with dark doorways | 1 | 727 | ds1 | D1RG2A |
| F058 | stone pillar / column | 1 | 405 | ds1 | D1RG26 |
| F059 | stone floor platform edge (pyramid) | 1 | 369 | ds2 | D23400 |
| F060 | grey stone-block wall with ladders and vent grilles | 1 | 360 | ds2 | D2RG37 |
| F061 | olive raised platform with gold edge | 1 | 332 | ds1 | D1RG0D |
| F062 | multicolour mosaic stream (pink, green, cyan) | 1 | 312 | ds1 | D1RG23 |
| F063 | golden sandbank beside a water channel | 1 | 279 | ds1 | D1RG2C |
| F064 | dark rock slab | 1 | 260 | ds1 | D1RG06 |
| F065 | ornate frieze / wall cap | 1 | 229 | ds1 | D1RG0D |
| F066 | stone floor ledge (Tyr) | 1 | 204 | ds2 | D2RG32 |
| F067 | long terraced hall roof with rubble | 1 | 190 | ds1 | D1RG1A |
| F068 | red carpet / blood floor in a hall | 1 | 152 | ds1 | D1RG27 |
| F069 | gold rock block | 1 | 119 | ds1 | D1RG0E |
| F070 | grey stone wall cap strip | 1 | 94 | ds1 | D1RG26 |
| F071 | crop field / garden rows | 1 | 70 | ds2 | D20104 |
| F072 | orange grate / hearth (Tyr) | 1 | 68 | ds2 | D2RG32 |
| F073 | grey tiled floor step (crypt) | 1 | 62 | ds2 | D24301 |
| F074 | pale carved stone wall strip (Tyr) | 1 | 59 | ds2 | D2RG32 |
| F075 | red brick column (Tyr) | 1 | 56 | ds2 | D2RG32 |
| F076 | small dark pool | 1 | 48 | ds1 | D1RG06 |
| F077 | dark pool in a stone frame | 1 | 48 | ds1 | D1RG29 |
| F078 | purple puddle | 1 | 39 | ds1 | D1RG27 |
| F079 | stone platform step (pyramid) | 1 | 35 | ds2 | D23400 |

Small details (under 30 cells, door jambs, sills, trims): F016 (D20105, D20107, D20109 (+1)), F037 (D23302, D23300), F038 (D23300, D23302), F039 (D23E00, D23E02), F080 (D2RG34), F081 (D2RG32), F082 (D2RG32), F083 (D1RG0F), F084 (D23A11), F085 (D24301), F086 (D1RG03), F087 (D1RG1E), F088 (D1RG27), F089 (D2RG32), F090 (D23400), F091 (D1RG07), F092 (D2RG32), F093 (D1RG2B), F094 (D24301), F095 (D1RG1A), F096 (D1RG0F), F097 (D1RG22), F098 (D24301), F099 (D1RG27), F100 (D1RG28), F101 (D23401), F102 (D2RG37), F103 (D1RG09), F104 (D1RG1D), F105 (D1RG21), F106 (D1RG22), F107 (D1RG23), F108 (D1RG26), F109 (D1RG27), F110 (D1RG27), F111 (D1RG27), F112 (D2RG32), F113 (D23302), F114 (D23302)

## Ground materials (122, ranked by areas)

| id | part | areas | cells | games | areas (most cells first) |
|---|---|---|---|---|---|
| M000 | black void round the map (no model) | 103 | 66162 | ds1 ds2 | D1RG1C, D1RG0D, D2RG3D, D23E02, D24500, D24301, D23D00, D23E00 (+95) |
| M001 | dark red rock with lava cracks (DS2 caves) | 50 | 36510 | ds2 | D23600, D2RG3F, D23E01, D23902, D23E00, D23910, D23601, D23821 (+42) |
| M002 | dark blue-grey cave flagstone | 12 | 5697 | ds2 | D23A11, D23A07, D23A01, D23A02, D23A08, D23A12, D23A04, D23A06 (+4) |
| M003 | lilac salt path | 10 | 5799 | ds2 | D24101, D24102, D24104, D24108, D24106, D24109, D24103, D24100 (+2) |
| M004 | packed earth path and grass | 8 | 17315 | ds2 | D2RG37, D20106, D20103, D20104, D20110, D20109, D20105, D20107 |
| M005 | dark red rubble cave floor | 8 | 12629 | ds2 | D2RG3D, D24501, D24500, D23D00, D23E02, D23E00, D24502, D23E01 |
| M006 | ochre sand ground (DS2) | 8 | 10729 | ds2 | D24101, D24102, D24104, D24108, D24100, D24109, D24106, D24103 |
| M007 | mossy stone floor | 8 | 1794 | ds2 | D24301, D24306, D24303, D24307, D24308, D24300, D24304, D24302 |
| M008 | flat dark fill (shadow; no model) | 8 | 1401 | ds2 | D23B03, D23B01, D23B06, D23B02, D23B05, D23B04, D23B00, D23B07 |
| M009 | dark grey slate slabs | 8 | 1011 | ds2 | D23B03, D23B01, D23B00, D23B04, D23B02, D23B05, D23B06, D23B07 |
| M010 | brown earth (DS2 caves) | 8 | 645 | ds2 | D24101, D24102, D24108, D24104, D24100, D24109, D24106, D24103 |
| M011 | pale cream sand ripples (DS2) | 7 | 9190 | ds2 | D23B07, D23B03, D23B04, D23B00, D23B06, D23B05, D23B02 |
| M012 | flat dark fill (shadow; no model) | 7 | 6450 | ds2 | D2RG3C, D23C01, D23C04, D23C05, D23C00, D23C02, D23C03 |
| M013 | purple stone cave floor | 7 | 3800 | ds2 | D2RG3C, D23C01, D23C04, D23C00, D23C02, D23C03, D23C05 |
| M014 | lilac stone floor | 7 | 1425 | ds2 | D23C01, D23C04, D23C02, D23C05, D23C00, D23C03, D2RG3C |
| M015 | dark moss and brown dirt floor | 7 | 1106 | ds2 | D24306, D24301, D24302, D24304, D24300, D24307, D24303 |
| M016 | pink sand ripples (DS1 desert floor) | 6 | 41708 | ds1 | D1RG1A, D1RG14, D1RG09, D1RG12, D1RG0A, D1RG0B |
| M017 | tan earth path | 6 | 4871 | ds2 | D24400, D24401, D2RG44, D20106, D2RG37, D20104 |
| M018 | orange patterned floor tiles | 6 | 3502 | ds2 | D23E02, D24500, D23E01, D23E00, D2RG3D, D23D00 |
| M019 | dark red brick floor | 6 | 320 | ds2 | D23A00, D23A06, D23A07, D23A05, D23A09, D23A02 |
| M020 | cloud bank | 5 | 3990 | ds2 | D24200, D24203, D24201, D24202, D24204 |
| M021 | dark red brick floor with moss | 5 | 908 | ds2 | D20109, D20107, D20110, D20105, D20106 |
| M022 | ochre sand ground (DS1) | 4 | 24106 | ds1 | D1RG04, D1RG05, D1RG02, D1RG03 |
| M023 | mauve plateau top | 4 | 10813 | ds1 | D1RG0A, D1RG12, D1RG14, D1RG09 |
| M024 | dark brown plateau top | 4 | 10786 | ds1 | D1RG04, D1RG02, D1RG05, D1RG03 |
| M025 | grey tiled interior floor | 4 | 9830 | ds2 | D23300, D23302, D23301, D2RG33 |
| M026 | brown earth (cloud region) | 4 | 5543 | ds2 | D24200, D24204, D24203, D24201 |
| M027 | dark grey stone floor | 4 | 592 | ds2 | D23301, D23302, D23300, D2RG33 |
| M028 | dark red cave floor (forest) | 4 | 331 | ds2 | D20102, D20101, D20100, D2RG01 |
| M029 | purple stone floor with red brick | 4 | 199 | ds2 | D24107, D24105, D24101, D24103 |
| M030 | beige gravel ground | 3 | 20798 | ds1 | D1RG23, D1RG21, D1RG22 |
| M031 | dark earth with grass | 3 | 5903 | ds2 | D24400, D24401, D2RG44 |
| M032 | dark grey-brown dirt ground | 3 | 4965 | ds1 | D1RG23, D1RG21, D1RG22 |
| M033 | cream sandstone floor | 3 | 1533 | ds2 | D23400, D23401, D2RG34 |
| M034 | dark earth and white path | 3 | 1058 | ds1 | D1RG21, D1RG23, D1RG22 |
| M035 | dark red brick floor (forest interiors) | 3 | 711 | ds2 | D20102, D20100, D20101 |
| M036 | dark grey tiled floor | 3 | 491 | ds2 | D23300, D23302, D2RG33 |
| M037 | dark earth cave floor | 3 | 380 | ds2 | D24400, D20106, D20104 |
| M038 | dark cave floor with roots | 3 | 104 | ds2 | D24201, D24202, D24203 |
| M040 | lava sea (DS1) | 2 | 17132 | ds1 | D1RG08, D1RG07 |
| M041 | rosy sand | 2 | 15956 | ds1 | D1RG0F, D1RG1F |
| M042 | tan city ground and flat rooftops | 2 | 11134 | ds1 | D1RG1D, D1RG1C |
| M043 | dark slate cave floor | 2 | 7448 | ds1 | D1RG1B, D1RG06 |
| M044 | dark slate rock | 2 | 6855 | ds1 | D1RG1B, D1RG06 |
| M045 | olive-gold ground | 2 | 6321 | ds1 | D1RG2D, D1RG2C |
| M046 | tan dirt ground | 2 | 6105 | ds1 | D1RG1E, D1RG1D |
| M047 | cream sand ripples (DS1) | 2 | 5795 | ds1 | D1RG2B, D1RG2A |
| M048 | sandstone tile floor (pyramid) | 2 | 4859 | ds2 | D23400, D23401 |
| M049 | lava (DS2 volcano) | 2 | 4835 | ds2 | D2RG3F, D23F00 |
| M050 | purple slate rock | 2 | 4545 | ds1 | D1RG06, D1RG1B |
| M051 | olive cobble | 2 | 3616 | ds1 | D1RG0E, D1RG2C |
| M052 | dark brown earth | 2 | 1170 | ds1 | D1RG02, D1RG05 |
| M053 | dark red rock ground | 2 | 917 | ds1 | D1RG07, D1RG08 |
| M054 | dark earth cave floor (edges) | 2 | 451 | ds2 | D24401, D2RG44 |
| M055 | teal water | 2 | 339 | ds1 | D1RG2D, D1RG2C |
| M056 | dark stone floor with sandstone bands | 2 | 323 | ds2 | D23400, D24301 |
| M057 | dark rock with lava sparks | 2 | 223 | ds2 | D2RG3F, D23F00 |
| M059 | rust-red woven floor (Tyr) | 1 | 11565 | ds2 | D2RG32 |
| M060 | grey-green plaster floor | 1 | 10258 | ds1 | D1RG29 |
| M061 | orange clay ground and plank roofs | 1 | 9205 | ds1 | D1RG26 |
| M062 | grey flagstone city floor | 1 | 7067 | ds1 | D1RG27 |
| M063 | yellow sandstone blocks | 1 | 5981 | ds1 | D1RG0E |
| M064 | tan dirt ground (variant) | 1 | 5120 | ds1 | D1RG1E |
| M065 | red brick wall tops | 1 | 5042 | ds1 | D1RG28 |
| M066 | tan stone rubble plaza | 1 | 4509 | ds1 | D1RG2B |
| M067 | dark teal stone floor | 1 | 4298 | ds1 | D1RG2D |
| M068 | blue-grey water | 1 | 4064 | ds1 | D1RG0D |
| M069 | pink flagstone floor | 1 | 3984 | ds1 | D1RG28 |
| M070 | dark grey flagstone | 1 | 3816 | ds1 | D1RG27 |
| M071 | dark brown rock block tops | 1 | 2141 | ds1 | D1RG1E |
| M072 | yellow sand by the water (D1RG0D) | 1 | 1957 | ds1 | D1RG0D |
| M073 | pink granite floor | 1 | 1599 | ds1 | D1RG1F |
| M074 | olive stone floor | 1 | 1400 | ds1 | D1RG0E |
| M075 | terracotta ground | 1 | 1364 | ds1 | D1RG22 |
| M076 | dark grey sand ripples | 1 | 1106 | ds1 | D1RG0B |
| M077 | pink tiled floor | 1 | 1061 | ds1 | D1RG0B |
| M078 | cobbled stone floor (El's temple) | 1 | 968 | ds2 | D2RG37 |
| M079 | olive earth path | 1 | 943 | ds1 | D1RG28 |
| M080 | dark grey sand ripples (variant) | 1 | 914 | ds1 | D1RG0B |
| M081 | pink wall cap | 1 | 678 | ds1 | D1RG0B |
| M082 | dark purple stone-block floor | 1 | 599 | ds2 | D23400 |
| M083 | olive stone floor (variant) | 1 | 505 | ds1 | D1RG0E |
| M084 | red scale roof tiles | 1 | 505 | ds1 | D1RG2A |
| M085 | white diamond-tiled floor (crypt) | 1 | 501 | ds2 | D24301 |
| M086 | dark earth in wall shadow | 1 | 421 | ds1 | D1RG2B |
| M087 | cream gravel floor (Tyr) | 1 | 351 | ds2 | D2RG32 |
| M088 | grey dune sand | 1 | 339 | ds2 | D23B07 |
| M089 | striped terrace / plank roof | 1 | 330 | ds1 | D1RG26 |
| M090 | brown floor with copper bands (pyramid) | 1 | 317 | ds2 | D23400 |
| M091 | dark stone in wall shadow | 1 | 312 | ds1 | D1RG2B |
| M092 | dark rock with lava sparks (variant) | 1 | 308 | ds2 | D2RG3F |
| M093 | dark grey sand ripples (variant 2) | 1 | 298 | ds1 | D1RG0B |
| M094 | rubble heap floor | 1 | 298 | ds2 | D24400 |
| M095 | pink tiled hall floor (fortress) | 1 | 292 | ds1 | D1RG03 |
| M096 | grey stone wall cap | 1 | 284 | ds1 | D1RG26 |
| M097 | green-yellow lichen floor | 1 | 269 | ds1 | D1RG2C |
| M098 | dark stone floor with sandstone steps | 1 | 264 | ds2 | D23400 |
| M099 | lilac plaza floor | 1 | 263 | ds1 | D1RG1D |
| M100 | olive grass over stone-block wall | 1 | 154 | ds2 | D2RG37 |
| M101 | pink wall trim | 1 | 148 | ds1 | D1RG03 |
| M102 | dark green stone floor with pale studs | 1 | 129 | ds2 | D24305 |
| M103 | torch-lit wall edge | 1 | 127 | ds1 | D1RG03 |
| M104 | blue pool in a stone frame | 1 | 121 | ds1 | D1RG29 |
| M105 | torch-lit wall edge (variant) | 1 | 95 | ds1 | D1RG03 |
| M106 | green-studded floor patch | 1 | 77 | ds1 | D1RG21 |
| M107 | pale stone floor strip (Tyr) | 1 | 69 | ds2 | D2RG32 |
| M108 | olive platform shards | 1 | 48 | ds1 | D1RG0D |
| M109 | hall roof | 1 | 33 | ds1 | D1RG1A |

Small details (under 30 cells, door jambs, sills, trims): M039 (D23302, D23300, D23301), M058 (D23300, D23302), M110 (D2RG32), M111 (D1RG0D), M112 (D1RG1A), M113 (D1RG0D), M114 (D2RG32), M115 (D1RG0D), M116 (D2RG32), M117 (D1RG1B), M118 (D1RG29), M119 (D23400), M120 (D1RG0D), M121 (D1RG1D)

## Pilot D1RG09: every part

| id | part | cells here | areas using it |
|---|---|---|---|
| F009 | mauve mesa cliff face (DS1 wall overlays) | 2627 | 4 |
| F007 | pale rock outcrop clusters (low rubble mounds) | 1041 | 5 |
| F103 | small detail | 2 | 1 |
| M016 | pink sand ripples (DS1 desert floor) | 6717 | 6 |
| M023 | mauve plateau top | 2139 | 4 |

## Pilot D1RG28: every part

| id | part | cells here | areas using it |
|---|---|---|---|
| F042 | red brick wall with lamps and vine-crested top | 2445 | 1 |
| F100 | small detail | 3 | 1 |
| M065 | red brick wall tops | 5042 | 1 |
| M069 | pink flagstone floor | 3984 | 1 |
| M079 | olive earth path | 943 | 1 |

## Every area: its parts

Part ids with the cells they cover in the area, most first (a cell is 16x16 DS pixels).

| area | features | materials |
|---|---|---|
| D1RG02 | F010:1709 F011:966 F020:231 | M022:5996 M024:3039 M052:599 |
| D1RG03 | F010:1792 F047:1489 F011:453 F086:12 | M022:5739 M024:1886 M095:292 M101:148 M103:127 M105:95 |
| D1RG04 | F010:2057 F011:397 F020:208 | M022:6333 M024:3100 |
| D1RG05 | F010:1973 F011:536 F020:267 | M022:6038 M024:2761 M052:571 |
| D1RG06 | F024:2956 F064:260 F076:48 | M043:3585 M044:2980 M050:2709 |
| D1RG07 | F026:2412 F029:966 F031:454 F091:7 | M040:8203 M053:460 |
| D1RG08 | F026:2076 F029:655 F031:387 | M040:8929 M053:457 |
| D1RG09 | F009:2627 F007:1041 F103:2 | M016:6717 M023:2139 |
| D1RG0A | F009:3118 F007:429 | M016:5850 M023:3134 |
| D1RG0B | F040:3330 F007:224 | M016:4895 M076:1106 M077:1061 M080:914 M081:678 M093:298 |
| D1RG0D | F052:1074 F061:332 F065:229 | M000:4614 M068:4064 M072:1957 M108:48 M111:11 M113:8 M115:6 M120:1 |
| D1RG0E | F048:1474 F069:119 F018:73 | M063:5981 M051:2819 M074:1400 M083:505 |
| D1RG0F | F025:3715 F083:14 F096:4 | M041:8795 M000:16 |
| D1RG12 | F009:2282 F028:976 F007:128 | M016:6144 M023:2787 |
| D1RG14 | F009:2614 F007:405 | M016:6760 M023:2753 |
| D1RG1A | F053:963 F067:190 F095:5 | M016:11342 M109:33 M112:11 |
| D1RG1B | F024:2760 | M044:3875 M043:3863 M050:1836 M117:2 |
| D1RG1C | F027:1399 | M000:7259 M042:3625 |
| D1RG1D | F027:1327 F051:1135 F104:2 | M042:7509 M046:2070 M099:263 M121:1 |
| D1RG1E | F050:1143 F087:10 | M064:5120 M046:4035 M071:2141 |
| D1RG1F | F045:1921 F025:1838 | M041:7161 M073:1599 |
| D1RG21 | F019:896 F028:828 F056:794 F017:779 F105:2 | M030:6913 M032:1591 M034:661 M106:77 |
| D1RG22 | F046:1490 F017:1218 F019:1190 F033:317 F097:4 F106:2 | M030:5557 M075:1364 M032:1316 M034:77 |
| D1RG23 | F017:1053 F019:378 F062:312 F033:84 F107:2 | M030:8328 M032:2058 M034:320 |
| D1RG26 | F043:1955 F058:405 F070:94 F108:2 | M061:9205 M089:330 M096:284 |
| D1RG27 | F049:1265 F068:152 F078:39 F088:10 F099:3 F109:2 F110:2 F111:2 | M062:7067 M070:3816 |
| D1RG28 | F042:2445 F100:3 | M065:5042 M069:3984 M079:943 |
| D1RG29 | F044:1941 F077:48 | M060:10258 M104:121 M118:2 |
| D1RG2A | F057:727 | M047:1613 M084:505 |
| D1RG2B | F041:2729 F093:6 | M066:4509 M047:4182 M086:421 M091:312 |
| D1RG2C | F018:1015 F063:279 | M045:891 M051:797 M097:269 M055:88 |
| D1RG2D | F018:1879 | M045:5430 M067:4298 M055:251 |
| D20100 | F022:115 | M035:177 M028:84 |
| D20101 | F022:80 | M035:177 M028:102 |
| D20102 | F022:171 | M035:357 M028:133 |
| D20103 | F003:13 | M004:542 |
| D20104 | F003:102 F071:70 | M004:259 M017:101 M037:7 |
| D20105 | F008:93 F003:2 F016:2 | M021:168 M004:76 |
| D20106 | F003:1138 F008:34 | M004:6523 M017:740 M021:94 M037:83 |
| D20107 | F008:134 F003:15 F016:2 | M021:198 M004:66 |
| D20109 | F008:100 F016:2 | M021:260 M004:81 |
| D20110 | F008:122 F003:12 F016:2 | M021:188 M004:151 |
| D23300 | F013:251 F015:10 F037:4 F038:2 | M025:4329 M036:257 M000:254 M027:108 M039:11 M058:1 |
| D23301 | F015:37 F013:35 | M025:924 M027:239 M000:40 M039:4 |
| D23302 | F013:366 F037:17 F015:13 F038:2 F113:2 F114:2 | M025:4234 M000:218 M036:192 M027:165 M039:13 M058:1 |
| D23400 | F059:369 F001:101 F079:35 F090:9 | M048:4372 M000:2301 M033:1038 M082:599 M090:317 M056:283 M098:264 M119:2 |
| D23401 | F101:3 | M000:499 M048:487 M033:410 |
| D23600 | F000:82 | M001:5469 M000:692 |
| D23601 | F000:88 | M001:1324 M000:456 |
| D23602 | F000:67 | M001:737 M000:621 |
| D23603 | F000:63 | M001:688 M000:426 |
| D23604 | F000:68 | M001:756 M000:400 |
| D23605 | F000:47 | M001:903 M000:544 |
| D23606 | F000:17 | M001:310 M000:90 |
| D23607 | F000:36 | M001:502 M000:297 |
| D23608 | F000:33 | M001:459 M000:229 |
| D23800 | F000:20 | M001:177 M000:83 |
| D23801 | F000:45 | M001:672 M000:391 |
| D23802 | F000:5 | M001:237 M000:155 |
| D23803 | F000:6 | M001:201 M000:190 |
| D23804 | F000:11 | M000:461 M001:455 |
| D23805 | F000:5 | M000:342 M001:208 |
| D23806 | F000:16 | M000:129 M001:128 |
| D23807 | F000:6 | M000:238 M001:193 |
| D23808 | F000:5 | M001:252 M000:180 |
| D23809 | F000:21 | M000:312 M001:266 |
| D23810 | F000:16 | M001:280 M000:233 |
| D23811 | F000:2 | M001:341 M000:298 |
| D23812 | F000:20 | M000:206 M001:193 |
| D23813 | - | M000:226 M001:164 |
| D23814 | F000:7 | M001:358 M000:353 |
| D23815 | F000:29 | M000:276 M001:251 |
| D23816 | F000:38 | M001:267 M000:248 |
| D23817 | F000:6 | M000:198 M001:137 |
| D23818 | F000:2 | M000:247 M001:114 |
| D23819 | F000:3 | M000:214 M001:102 |
| D23820 | F000:5 | M000:335 M001:256 |
| D23821 | F000:48 | M001:1134 M000:491 |
| D23822 | F000:90 | M001:699 M000:289 |
| D23823 | F000:8 | M001:192 M000:182 |
| D23824 | F000:6 | M001:144 M000:129 |
| D23900 | F000:32 | M001:199 M000:44 |
| D23901 | F000:60 | M001:789 M000:258 |
| D23902 | F000:289 | M001:1839 M000:928 |
| D23903 | F000:34 | M001:331 M000:147 |
| D23904 | F000:26 | M001:353 M000:137 |
| D23905 | F000:45 | M000:316 M001:309 |
| D23906 | F000:77 | M001:995 M000:339 |
| D23907 | F000:92 | M001:885 M000:617 |
| D23908 | F000:21 | M001:430 M000:146 |
| D23909 | F000:27 | M001:270 M000:206 |
| D23910 | F000:136 | M001:1558 M000:688 |
| D23911 | F000:70 | M001:827 M000:578 |
| D23A00 | F032:526 | M019:236 M000:178 |
| D23A01 | F001:222 | M000:774 M002:663 |
| D23A02 | F001:41 | M000:820 M002:563 M019:1 |
| D23A03 | F032:41 | M000:235 M002:108 |
| D23A04 | F001:43 | M000:453 M002:293 |
| D23A05 | - | M000:166 M002:144 M019:20 |
| D23A06 | F001:18 | M000:324 M002:291 M019:27 |
| D23A07 | F001:90 | M002:1175 M000:733 M019:27 |
| D23A08 | F001:35 | M000:494 M002:378 |
| D23A09 | F001:18 | M000:178 M002:155 M019:9 |
| D23A10 | F001:6 | M000:195 M002:183 |
| D23A11 | F001:57 F084:13 | M000:1432 M002:1430 |
| D23A12 | F001:138 | M000:491 M002:314 |
| D23B00 | - | M011:188 M009:129 M008:123 |
| D23B01 | - | M008:239 M009:161 |
| D23B02 | - | M008:170 M011:128 M009:102 |
| D23B03 | - | M011:876 M008:369 M009:275 |
| D23B04 | - | M011:437 M008:149 M009:118 |
| D23B05 | - | M008:163 M011:138 M009:79 |
| D23B06 | - | M008:182 M011:157 M009:79 |
| D23B07 | F054:927 | M011:7266 M088:339 M009:68 M008:6 |
| D23C00 | F005:154 | M012:239 M013:192 M014:187 |
| D23C01 | F005:191 | M012:654 M013:414 M014:414 |
| D23C02 | F005:123 | M012:194 M013:192 M014:192 |
| D23C03 | F005:71 | M013:136 M012:124 M014:96 |
| D23C04 | F005:458 | M012:631 M014:318 M013:313 |
| D23C05 | F005:115 | M012:282 M014:188 M013:129 |
| D23D00 | F000:145 F006:43 F035:19 F036:14 | M000:2486 M005:1765 M018:32 |
| D23E00 | F000:801 F034:88 F006:74 F039:2 | M000:2463 M001:1634 M005:640 M018:605 |
| D23E01 | F000:886 F006:88 | M001:2168 M000:2144 M018:656 M005:326 |
| D23E02 | F000:1036 F006:151 F034:88 F039:2 | M000:3793 M018:1120 M001:1014 M005:954 |
| D23F00 | - | M049:318 M057:1 |
| D24100 | F002:286 F023:14 | M006:399 M003:236 M010:50 |
| D24101 | F002:735 F023:120 F014:14 | M006:4215 M003:1708 M010:193 M029:8 M000:4 |
| D24102 | F002:713 F023:120 | M006:4139 M003:1611 M010:181 |
| D24103 | F002:127 F014:4 | M003:285 M006:168 M010:25 M000:8 M029:1 |
| D24104 | F002:156 | M006:577 M003:505 M000:68 M010:56 |
| D24105 | F014:142 | M000:242 M029:84 M003:64 |
| D24106 | F002:159 | M003:487 M006:309 M010:30 M000:20 |
| D24107 | F014:245 F002:3 | M000:157 M029:106 M003:37 |
| D24108 | F002:249 | M006:523 M003:500 M010:65 |
| D24109 | F002:168 | M006:399 M003:366 M010:45 M000:24 |
| D24200 | F012:1433 | M026:5141 M020:3515 M000:80 |
| D24201 | F021:243 F012:5 | M000:613 M020:98 M038:91 M026:11 |
| D24202 | F021:150 F012:8 | M000:314 M020:77 M038:11 |
| D24203 | F012:80 F021:13 | M020:276 M026:158 M000:85 M038:2 |
| D24204 | - | M000:271 M026:233 M020:24 |
| D24300 | F004:35 | M000:148 M007:72 M015:40 |
| D24301 | F004:502 F073:62 F085:13 F094:6 F098:4 | M000:2737 M007:1223 M085:501 M015:407 M056:40 |
| D24302 | F004:25 | M000:143 M015:104 M007:16 |
| D24303 | F004:28 | M000:150 M007:107 M015:4 |
| D24304 | F004:26 | M000:143 M015:98 M007:22 |
| D24305 | F055:890 | M000:1285 M102:129 |
| D24306 | F004:339 | M000:1670 M015:438 M007:189 |
| D24307 | F004:44 | M000:149 M007:88 M015:15 |
| D24308 | F004:69 | M000:148 M007:77 |
| D24400 | F003:825 | M031:3019 M017:1657 M094:298 M037:290 |
| D24401 | F030:935 | M031:1682 M017:877 M054:246 |
| D24500 | F000:1133 F006:269 | M000:2947 M005:2445 M018:909 |
| D24501 | F000:1369 | M005:2803 M000:692 |
| D24502 | F000:41 | M005:328 M000:43 |
| D2RG01 | - | M028:12 |
| D2RG32 | F066:204 F072:68 F074:59 F075:56 F081:27 F082:23 F089:10 F092:7 F112:2 | M059:11565 M087:351 M107:69 M110:24 M114:7 M116:3 |
| D2RG33 | F013:245 F015:4 | M025:343 M000:308 M027:80 M036:42 |
| D2RG34 | F080:29 | M000:1328 M033:85 |
| D2RG36 | - | M000:85 |
| D2RG37 | F003:705 F060:360 F102:3 | M004:9617 M078:968 M017:698 M100:154 |
| D2RG38 | - | M000:207 |
| D2RG3C | F005:311 | M012:4326 M013:2424 M014:30 |
| D2RG3D | F000:402 F006:106 F035:38 F036:16 | M000:3904 M005:3368 M018:180 |
| D2RG3F | F000:1790 | M049:4517 M001:4340 M000:836 M092:308 M057:222 |
| D2RG42 | - | M000:48 |
| D2RG43 | - | M000:180 |
| D2RG44 | F030:160 | M031:1202 M017:798 M054:205 |
