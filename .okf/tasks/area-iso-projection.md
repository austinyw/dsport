---
type: task
title: 'Areas in isometric: one DS-cell-to-IE-pixel projection for all area and script data'
description: 'Route every DS cell -> IE pixel conversion (about 40 sites in 11 files) through one projection with a per-area DS/iso switch, so actors, doors, triggers, entrances, search/height/light maps, script points and box tests can all be built isometric.'
status: draft
task_state: open
priority: 5
size: L
depends_on: []
touches: [tools/rgn2area.py, tools/doors.py, tools/translate/bafbuild.py, tools/translate/actions.py, tools/translate/driver.py, tools/build_game.py, tools/build_ds2.py, tools/music.py, tools/creature_spells.py, tests/scenarios]
tags: [areas, art, translator, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:00:00Z
---

# Areas in isometric: one DS-cell-to-IE-pixel projection for all area and script data

**Opened (user, 2026-12-18).** Area art direction: every DS area becomes a BG2-style pre-rendered isometric 3D background (reference `extract/ie/bg2/areas/AR0017.png`, `AR0046.png`; see [IE area art](/reference/ie-area-art.md), reference only, never shipped). The user chose to assemble a modeled 3D scene per area, and **to change DS's layout to isometric**: non-walkable/search data and script data are re-projected to match. The old area3d approach (Blender scene generated tile by tile from the DS layout) was closed as a dead end ([area3d-from-layout](/tasks/area3d-from-layout.md): D1RG09 right geometry, wrong colours; D1RG28 right colours, wavy walls). Pilot areas: D1RG09 (exterior) and D1RG28 (city).

## Context
- Cell -> pixel conversions found by `grep -E '\* ?16\b|// ?16\b'` (2026-12-18): rgn2area.py 15 (`to_area` is a partial central point), bafbuild.py 5, creature_spells.py 5, music.py 5, build_game.py 3, driver.py 2, actions.py 1, build_ds2.py 1, doors.py 1, pregens.py 1, uimixui.py 1. Not all are positions (check each).
- In iso a DS rectangle becomes a diamond; IE `Exists(obj[rect])` / `[x.y.x2.y2]` object filters are axis-aligned only. Script box tests (e.g. D2RG33 `Exists(Player1[1824.0.6144.4704])`) need another form: a union of rectangles, a region trigger (InfoPoint polygon) set by an IE-side script, or a distance test.
- Search/height/light maps: IE search map cells are 16x12 px (check gemrb-facts.md); re-rasterize DS walkability onto the iso grid from the projected cell polygons, not by resampling the image.
- Area size: an iso area of a DS w x h cell grid is a diamond in a bounding box of about (w+h) x (w+h)/2 cells; empty corners are non-walkable.

## Approach
1. Inventory every conversion site; mark which are positions, sizes, distances (ranges in DS cells stay in cells: convert by the projection's scale, not its offset).
2. One module (e.g. `tools/areaproj.py`): `to_px(rid, x, y)`, `rect_to_poly(rid, rect)`, `scale`, with the mode per area (a list of iso areas, default DS) so the port keeps working while areas move over one by one.
3. Rewrite box tests for iso areas; pick the form by what GemRB supports (gemrb-facts.md first).
4. Selftest: DS mode output byte-identical to main on every area (no behaviour change); iso mode round-trips cells.

## Done when
All conversions go through the module (grep shows none left outside it), DS-mode builds of DS1 and DS2 are unchanged (diff of built ARE/BAF/BMP against main), an iso build of D1RG09 and D1RG28 completes, and the suite passes.
