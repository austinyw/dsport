---
type: task
title: 'Compare the DS2 sub-area maps with a DS2 automap capture'
description: 'Check against a DOSBox capture of DS2''s automap that interior pictures (D2RG01 room 0, BMP 20126) use the region palette, and how DS2 places the picture in its frame.'
status: draft
task_state: proposed
priority: 7
size: S
parent: ds2-submap-minimaps
touches: [tools/build_ds2.py]
tags: [ds2, areas, ui, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Compare the DS2 sub-area maps with a DS2 automap capture

**Opened (agent, 2026-12-10)** from [ds2-submap-minimaps](/tasks/ds2-submap-minimaps.md).

`build_ds2.submap_picture` draws each picture with PAL 1000 whose magenta slots 32..95 come from the region palette. Outdoor pictures look right that way (D20105 / BMP 20125: forest, paths, the walled buildings). Interior ones come out dark (D20100 / BMP 20126: a dark-red brick texture; with PAL 1002 it is blue-grey brick), and there is no DS2 automap in [DS2 screen captures](/reference/ds2-captures.md) to say which palette DS2 uses there, nor how it places a small picture in its 265x178 frame (BMP 20120).

## Do
- The user takes DOSBox captures of DS2's automap in D2RG01's first building (room 0,0+24,16) and outdoors in D2RG01.
- Match palette and placement in `submap_picture`; the `ds2_submap_map` shots are the GemRB side.

## Justification
The task asked for a check against DS2's own automap; only a capture can settle the interior palette.
