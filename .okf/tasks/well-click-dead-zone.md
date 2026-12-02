---
type: task
title: 'Clicks on the upper part of an object info point do nothing'
description: 'D1RG29 well 1250 (info point Obj1250_0, poly y 3969-4137): a click at (3297, 4053) neither moves the party nor starts W1250, while (3297, 4120) works.'
status: draft
task_state: open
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
