---
type: task
title: 'D1RG29 well: the info point box covers only the pool''s lower part'
description: 'Obj1250_0 spans y 3969-4137, while the pool and its red plant reach up to about 3730; the use point (3304, 3882) lies inside the pool.'
status: draft
task_state: open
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

## Context
- Seen in [well-click-dead-zone](/tasks/well-click-dead-zone.md) screenshots (shots of `usewith_infopoint`): the dark pool with the red plant at its top spans about y 3730-4045 at x ~3230-3530. The box is x 3231-3363, y 3969-4137: the pool's lower edge, its stone border and the sand below. Clicking the plant or the pool's middle does nothing.
- The box comes from `object_boxes` after the OJFF anchor fix of [sprite-orientation-audit](/tasks/sprite-orientation-audit.md). Compare with DS1: where does a click on the well work in the original game?

## Done when
The box matches DS1's clickable area for the well (and for objects built the same way), and `usewith_infopoint` still passes.
