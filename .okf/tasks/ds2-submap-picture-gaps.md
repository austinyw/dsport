---
type: task
title: 'DS2 map pictures no REQUEST 34 site names'
description: 'Match the 63 DS2 automap BMPs (20100+) no table site uses to the 85 sub-areas without a picture (D2RG38 has 35 pictures and 25 rooms but no site sets one).'
status: draft
task_state: in-progress
priority: 6
size: S
parent: ds2-submap-minimaps
touches: [tools/translate/submaps.py, tools/build_ds2.py]
tags: [ds2, areas, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 map pictures no REQUEST 34 site names

**Opened (agent, 2026-12-10)** from [ds2-submap-minimaps](/tasks/ds2-submap-minimaps.md).

`build_ds2.submap_picture` gives 34 of the 119 sub-areas DS2's automap picture, the ones whose table entry ([DS2 sub-maps](/reference/ds2-sub-maps.md)) has a REQUEST 34 BMP. RESOURCE.GFF has 96 pictures; these 63 are used by no table entry:
20104-20107, 20120 (the frame), 20131-20133, 21401, 21450-21453, 21455-21458, 21501-21525, 21527-21535, 21575, 21625, 21626, 21725, 21728, 21729, 21731-21733, 21950-21952.
D2RG38 (block 21500) has 35 pictures but its 25 rooms (GPL 81's `COMPARE(gnum[60])` table) set none in the table; D2RG36 (21450) 9 pictures for 9 rooms with only one matched. So the pictures are probably set by REQUEST 34s the table does not read (a computed argument, or a site in another chunk than the border's).

## Do
- Find the REQUEST 34 sites the table misses (`submaps.py` reads only the ones next to a REQUEST 33), and add their BMP to the matching sub-map.
- Region area D2RG32 (one whole-region border, BMP 21350) and blocks with no region (2010x: region 0; 2195x: region 0x4A, not converted?): decide whether they belong anywhere.

## Justification
The user asked for DS2's sub-map pictures as the areas' maps (2026-12-07); this covers the rest of them.
