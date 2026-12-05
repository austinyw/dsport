---
type: task
title: 'DS2: several USEWITH registrations on one object (door 2974 wards)'
description: 'Door 2974 in D2RG32 gets four USEWITH registrations (GPL 146@0x04fe-0x051f, items 30000/30002/30001/30003, all to GPL 137@0x0001), translated as handlers 1-4 guarded by TW2974 = k; TW2974 holds one value, so the area init leaves it at 4 and handlers 1-3 never run. Nothing sets UW2974 either: the door has no W entry, so no ward can be removed in play.'
status: draft
task_state: proposed
parent: ds2-ward-door-stairs
priority: 3
size: M
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tools/translate/bafbuild.py, tools/translate/actions.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: several USEWITH registrations on one object (door 2974 wards)

**Opened (agent, 2026-12-04):** from [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). The field-7 ward bits now translate and `tests/scenarios/ds2_ward_door.json` proves them, but only by setting `TW2974` / `UW2974` itself.

- `D2RG32.baf`: one arm block sets `TW2974` = 4 (the last registration); the handler blocks test `TW2974` = 1..4. A per-object `TW` cannot hold four live registrations with different items. Fix idea: one trigger var per (object, item) registration, or a bit set in `TW<oid>`.
- No `SetGlobal("UW2974",...)` anywhere: door 2974 has no USEWITH entry (the `W<oid>` root / info-point entry block in [Object triggers](/translation/object-triggers.md) covers actors and info points, not doors?). Check how a door gets item use in GemRB (door `Clicked` with an item, or an info point over the door).

## Done when
Using each elemental item (30000-30003) on door 2974 in play clears its ward, and a scenario does it through the door's dialog or click rather than by setting `TW2974`/`UW2974`.
