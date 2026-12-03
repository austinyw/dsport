---
type: task
title: 'Clicks on the upper part of an object info point do nothing'
description: 'D1RG29 well 1250 (info point Obj1250_0, poly y 3969-4137): a click at (3297, 4053) neither moves the party nor starts W1250, while (3297, 4120) works.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/sprite-orientation-audit.md]
touches: [tools/translate/bafbuild.py, tests/scenarios/usewith_infopoint.json]
tags: [infopoints, clicks]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Clicks on the upper part of an object info point do nothing

## Goal
A click anywhere on an object's info point box starts its USE handler, as in DS1.

## Context
- Found in [sprite-orientation-audit](/tasks/sprite-orientation-audit.md): after the OJFF anchor fix the well's box moved to x 3231-3363, y 3969-4137 (use point 3304, 3882 north of the pool). `usewith_infopoint` clicking (3297, 4053) failed ("dialog did not start", the party never moved); (3297, 4120) passes. The scenario now clicks 4120.
- Not the use point's walkability: a `use_point` variant that requires all 8 neighbour cells walkable (moved it to 3304, 3870) changed nothing.
- Ideas: another region or the pool's search-map cells (SR 2) over the click spot; GemRB's GameControl info-point hit test (visibility / explored check); the box itself may not match the well art (the area there shows a dark pool, a red plant at its top edge).

## Done when
The reason is known; a click in the box's middle works (fix the box, the use point or the click path), and `usewith_infopoint` clicks the box center; all scenarios pass.

## Outcome (2026-12-02)
- **Cause: Player1 stood on the clicked spot.** The scenario's party (Player1, "Jora the ...") stands at the pool's lower edge, about (3285, 4040), right on the box centre. GemRB's `GameControl::UpdateCursor` takes the actor under the mouse first (`lastActor`, the feet circle), and a click with `lastActorID` set and no target mode is a selection click (`OnMouseUp` -> `MakeSelection`). So nothing walked and nothing USEd. (3297, 4120) is clear of her circle and works. Seen in the screenshots: Player1's green circle and name tooltip under the cursor at 4053.
- Ruled out by runs (scratch scenarios, not kept): fog (`Explore()` before the click: still failed), the invisible sight sensor `Sensor1250` at (3294, 4134) (`DestroySelf` first: still failed), the area-point click landing elsewhere (an aimed click read GemRB's mouse point under the window centre: exactly the target, dx = dy = 0), and other regions (only `Obj1250_0` covers the point). A grid of clicks in the box failed everywhere except y 4120, which matched the actor theory, not the box.
- **Fix (scenario only):** `usewith_infopoint` starts the party at (3200, 4170), clear of the box, and clicks the box centre (3297, 4053). Starts at (3200, 4170) and (3400, 4170) both pass. No translator change: in play, a player clicking their own character gets the same selection, so this is not a port bug.
- Loose end: Player1 is not at the scenario's `start.pos` (3312, 4330) when the click comes, but at the pool edge (this GemRB has no `NearLocation` trigger to check it by script; the screenshots show it). Filed as [harness-start-pos-drift](/tasks/harness-start-pos-drift.md). The box (y 3969-4137) also covers only the lower part of the pool art; the pool and its red plant reach about 3730. Filed as [well-box-vs-art](/tasks/well-box-vs-art.md).