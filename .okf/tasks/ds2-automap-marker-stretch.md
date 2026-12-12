---
type: task
title: 'Place DS2 automap pictures so the party markers sit as in DS2'
description: 'DS2 maps the camera border rect onto the automap picture per axis; the port keeps the picture aspect, so markers sit only roughly on it. Decide between stretching the picture onto the rect or keeping the art undistorted.'
status: draft
task_state: done
verify: [ds2_submap_map]
priority: 7
size: S
parent: ds2-automap-capture-check
touches: [tools/build_ds2.py]
tags: [ds2, areas, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Place DS2 automap pictures so the party markers sit as in DS2

**Opened (agent, 2026-12-10)** from [ds2-automap-capture-check](/tasks/ds2-automap-capture-check.md).

DS2's automap routine (DSUN.EXE file 0x89939..0x89a9b) draws the picture unscaled, centred in a 186x139 box, and places each party marker at `pic_x + (x - border_x0) * pic_w / border_w` (same for y): the picture stands for the whole camera border rect, whatever its aspect. GemRB places markers by the MOS/area ratio, so `build_ds2.submap_picture` would have to stretch the picture onto the sub-map's rect per axis to give the same marker positions; today it scales by a whole factor with the aspect kept and centres it, so markers only roughly sit on the drawing (D2RG42's 25x36-cell room has a 70x181 picture).

## Do
- The user decides: stretch onto the rect (markers as in DS2, art distorted up to ~1.8x on one axis) or keep the aspect.
- If stretch: resize the picture to the rect (nearest) in `submap_picture`, check `ds2_submap_map` shots.

## Justification
Matches where DS2 shows the party on its automap; the choice trades art fidelity for marker accuracy, so the user picks.

## Needs user (agent, 2026-12-11)
Claimed by a worker after the bulk promotion (5bcc15ea), but that commit records no choice for this task, and the choice is the whole task. Nothing was changed in `tools/build_ds2.py`.

**Question:** in `build_ds2.submap_picture` (tools/build_ds2.py:47), should the DS2 automap picture be
- **(a) stretched** onto the sub-map's rect per axis (nearest resize, `big = pim.resize((round(bw), round(bh)))` placed at `(bx0, by0)`): party markers land where DS2 puts them on the drawing; the art is distorted, up to ~1.8x on one axis (D2RG42: 70x181 picture for a 25x36-cell room), or
- **(b) kept** as now (whole-pixel scale, aspect kept, centred on the rect): crisp art, markers only roughly on the drawing.

Agent's recommendation: (a), since the automap's job is showing where the party is and DS2 itself maps the rect onto the picture per axis; the distortion is on small stone-framed pictures. Answer with a/b in this section and set `task_state: open`; the (a) change is ~5 lines plus a `ds2_submap_map` shot check.

## Decision (user, 2026-12-12)
**(a) Stretch** the picture onto the sub-map's rect per axis (nearest resize in `build_ds2.submap_picture`), so the party markers land where DS2 puts them; check with `ds2_submap_map` shots.
## Result (agent, 2026-12-12)
**Result:** `build_ds2.submap_picture` now resizes the picture (nearest) to the sub-map's rect per axis and pastes it at the rect's corner (no centring or clamping), so GemRB's MOS/area marker placement matches DS2's rect-to-picture mapping; the stone background keeps its whole-pixel scale. Checked with `harness.py ds2_submap_map --ds2` (pass; shot d24201_map shows D2RG42's tall picture filling the room rect, top to bottom, with the party marker on the drawn room; d20100_map fills its rect).
