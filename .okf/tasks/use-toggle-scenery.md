---
type: task
title: 'Using a toggle object toggles it (IT1R flag 1)'
description: 'In DS, using a non-door object whose item type has IT1R flag 1 toggles object flag 0x40 like REQUEST 5. Find those objects and make them toggle when used.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/toggle-state-objects.md]
touches: [tools/doors.py, tools/rgn2area.py, tools/translate/bafbuild.py]
tags: [objects, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T05:00:00Z
---

# Using a toggle object toggles it (IT1R flag 1)

## Goal
Objects that DS toggles when the player uses them (not only by script) switch state in GemRB too.

## Context
- dsun-exe-reference, Use (`6BB8:0B56`): "A non-door whose item type has flag 1 (`IT1R` +0x0F) toggles object flag 0x40 and plays the header word 0x44 start, as `REQUEST(5)`." The object's use trigger runs next.
- [Translator internals](/translation/translator-internals.md) "Toggled scenery": scripted toggles are hidden ARE doors `DR<oid>` worked by `TQ<oid>` and area-script blocks. Only objects a GPL toggles with a literal REQUEST 5 are doors now (`doors.toggled_ids`).

## Approach
List objects whose IT1R type has flag 1 and SCMD byte 0x44 set. Add them to the scenery doors; a click (the existing USE dispatch, or the door made clickable) sets `TQ<oid>` before the use handler runs.

## Done when
A scenario uses such an object and sees its door switch.

## Depends on
- [toggle-state-objects](/tasks/toggle-state-objects.md)
