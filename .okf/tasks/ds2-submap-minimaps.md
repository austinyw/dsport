---
type: task
title: 'DS2 sub-area maps from the OVERHEAD_MAP pictures'
description: 'Give each DS2 sub-area its map-window picture from RESOURCE.GFF BMPs 20100+ (region*25 + a + 20100), and a drawn map for the sub-maps without one.'
status: draft
task_state: done
verify: [ds2_submap_map, ds2_submap_areas]
priority: 5
size: S
parent: ds2-sub-map-regions
depends_on: [/tasks/ds2-submap-area-split.md]
touches: [tools/build_ds2.py]
tags: [ds2, areas, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 sub-area maps from the OVERHEAD_MAP pictures

**Opened (agent, 2026-12-10):** step 3 of the [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) plan.

## Do
- Convert the 96 BMPs (`20104..21952`) to each sub-area's small map (the map window's MOS), matched through the REQUEST 34 index in [ds2-submap-table](/tasks/ds2-submap-table.md).
- Sub-maps with no BMP (D2RG3A, D2RG45, D2RG3F in the parent's inventory): keep the map the build makes from the tiles today.
- Check one in game against DS2's automap (scale, which part of the picture shows).

## Done when
Every DS2 sub-area has a map picture, and a screenshot of one is compared with its BMP.

## Justification
The user asked for DS2's sub-map pictures as the areas' maps (2026-12-07).

## Result (agent, 2026-12-10)
**Result:** `build_ds2.submap_picture` makes the REQUEST 34 picture the minimap of 34 of the 119 sub-areas (D2RG01 7/7, D2RG42 5/5, D2RG3C 4/6, ...); the other 85 keep the tile map: their sites set no picture (D2RG38's 25 rooms none, though RESOURCE.GFF has 35 pictures for it), or the BMP is missing (D2RG3C 21603). Doc: [area conversion](/conversion/area-conversion.md) "DS2 sub-area maps".
- **Palette**: PAL 1000 has magenta in slots 32..95 (the region's colours); the picture is drawn with PAL 1000 plus the region palette there. PAL 1000 alone drew D20100 all magenta.
- **Layout**: canvas = sub-area minimap scaled to fit the 672x582 map control, filled with BMP 20120's stone, picture scaled by a whole factor and centred on the sub-map rect, quantized to the region palette (the stone turns black where the region palette has no greys).
- **Checked in game** (`ds2_submap_map` shots): D20100 shows BMP 20126 (the outline with the notch at the bottom right, dark red like the tavern's own floor), party marker inside; D24201 shows BMP 21752 (the tall cave) with the party on the cave's right edge, on stone. Before `Explore()` the map of a fresh area is all black (fog of war). `--prove`: main FAIL (D20100.MOS 384 wide), this build PASS.
- No DS2 automap capture exists to compare palette/placement with DS2 itself: [ds2-automap-capture-check](/tasks/ds2-automap-capture-check.md). Unused pictures: [ds2-submap-picture-gaps](/tasks/ds2-submap-picture-gaps.md).
