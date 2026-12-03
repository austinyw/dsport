---
type: task
title: 'D1RG29 well: the info point box covers only the pool''s lower part'
description: 'Obj1250_0 spans y 3969-4137, while the pool and its red plant reach up to about 3730; the use point (3304, 3882) lies inside the pool.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [infopoints, clicks, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# D1RG29 well: the info point box covers only the pool's lower part

## Goal
An object's info point box covers the art a DS1 player would click.

Result: no change needed; the box already fits the well's sprite, the "pool" is background basin tiles.

## Context
- Seen in [well-click-dead-zone](/tasks/well-click-dead-zone.md) screenshots (shots of `usewith_infopoint`): the dark pool with the red plant at its top spans about y 3730-4045 at x ~3230-3530. The box is x 3231-3363, y 3969-4137: the pool's lower edge, its stone border and the sand below. Clicking the plant or the pool's middle does nothing.
- The box comes from `object_boxes` after the OJFF anchor fix of [sprite-orientation-audit](/tasks/sprite-orientation-audit.md). Compare with DS1: where does a click on the well work in the original game?

## Done when
The box matches DS1's clickable area for the well (and for objects built the same way), and `usewith_infopoint` still passes.

## Outcome (2026-12-02)
- **The box is right; the premise was a misread.** Rendering the region (`Region.render_indexed`, with and without objects) and cropping the built `work/ds1/merged/areas/D1RG29.png` at x 3000-3600, y 3600-4260 with the box drawn: `Obj1250_0` (x 3231-3363, y 3969-4137) frames the well sprite exactly (OJFF 1250: 44x56 px, anchor (21, 55), placed at (1098, 1394), scale 3, crop y0 16). The "red plant" is the fountain's red sphere, the top of that sprite (y 3969). The dark "pool" reaching up to ~3730 is the basin floor in the background tiles (present in the render without objects), not part of object 1250.
- The water arcs around the fountain are three separate objects (10466, 10467, 10468) with no script, info point or handler, so DS1 gives them no USE either.
- The use point (3304, 3882) sits north of the box on walkable basin floor, as `use_point` intends (outside the box, 16 px margin).
- No translator change, so `usewith_infopoint` is unaffected (not re-run).
- Not checked: the original DS1 click test. There is no way to run DS1 here; the claim rests on DS1 objects being clicked by their sprite, which matches how `object_boxes` and the area art are built.
