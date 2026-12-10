---
type: task
title: 'DS2 sub-area maps from the OVERHEAD_MAP pictures'
description: 'Give each DS2 sub-area its map-window picture from RESOURCE.GFF BMPs 20100+ (region*25 + a + 20100), and a drawn map for the sub-maps without one.'
status: draft
task_state: proposed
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
