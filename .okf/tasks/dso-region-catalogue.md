---
type: task
title: 'DSO: catalogue of its new regions as a design reference'
description: 'Write an OKF reference page for Dark Sun Online''s regions: for each of the ~50 real new areas (Balic, Altaruk, Shadow Square, Pirate Cove, the Underdark, Clockwork Isle, ships, guild halls...) its id, size used, object placements and the scripts that drive it, with thumbnails kept under the gitignored extract/dso/.'
status: draft
task_state: open
priority: 7
size: M
depends_on: []
touches: [extract/dso, .okf/reference/dark-sun-online.md]
tags: [dso, research, reference, maps]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# DSO: catalogue of its new regions as a design reference

**Opened (user, 2026-12-08):** from the DSO survey: Dark Sun Online is a reference only (never ported, nothing shipped), mined for ideas.

## Context
- `tools/region.py extract/dso/game all --objects -o extract/dso/maps` renders all 90 regions (2026-12-08); `extract/dso/sheets/maps.png` is a thumbnail sheet of them.
- 78 of the 90 region names are not in DS1/DS2. About 30 are filler (blank colour-sand fields `RGN01A`-`RGN029`, `RGN058`; salt-flat arenas `RGN04D`-`RGN04E`, `RGN05C`-`RGN063`; `Limbo 1/2` are tile/object palettes). Real new areas include Balic (19), Dwarven Silt (31), Lava1/2 (35, 40), Mines (38), Pirate Cove (39), Underdark (3A), Elven Caravan (3B), Clockwork Minis/Isle/Anti-clock (3D, 50, 57), Island Minis (41), Below Tyr (43), Caravan Way (46), Shadow Square and its 8 houses (47, 64-6B), Arena (48), Altaruk (49), Fields (4A), Murder Mystery Ship / Storm Ship / Merchant-Pirate Ship (4B, 55, 56), Great Spyre (4C), Defiler vs Defiler (4F), Three Sands (51), Catacombs (53), Blasted Land (54), Temple (59), Org. Underground (5A), Underbrown (5B), Guild Halls 1-6 (0F-14), Rich Tyr 3-7 (6E-72).
- Same-name regions reworked from DS2 (tile bytes differing / 12544): Tyr 4015, VA Headquarters 11631, Pyramid 8231, El's Temple 11053, Cosmos 11402, UnderTyr 9157; Mosaic and Cloud have identical tiles but different placements.
- Copyright: tiles and renders stay in gitignored `extract/dso/`; the reference page holds descriptions, ids and counts only, no DSO images.

## Do
1. For each non-filler region: id, name, used extent of the 128x98 grid, placement count, notable objects (from ETAB + OJFF names), linked scripts (GPL ids that reference it), a one-line description from the render.
2. For the six reworked DS2 regions, say what changed (new districts, removed areas).
3. Write it to `.okf/reference/dark-sun-online.md` (with a short intro on DSO, the hard-linked view and the never-ship rule), validate with the okf validator.

## Done when
The page lists every non-filler region with the fields above and is valid OKF.
