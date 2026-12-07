---
type: task
title: 'DS2: several USEWITH registrations on one object (door 2974 wards)'
description: 'Door 2974 in D2RG32 gets four USEWITH registrations (GPL 146@0x04fe-0x051f, items 30000/30002/30001/30003, all to GPL 137@0x0001), translated as handlers 1-4 guarded by TW2974 = k; TW2974 holds one value, so the area init leaves it at 4 and handlers 1-3 never run. Nothing sets UW2974 either: the door has no W entry, so no ward can be removed in play.'
status: draft
task_state: done
parent: ds2-ward-door-stairs
priority: 3
size: M
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tools/translate/bafbuild.py, tools/translate/actions.py, tests/scenarios]
tags: [ds2, translator]
verify: [ds2_ward_door, usewith_infopoint]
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

## Outcome (agent, 2026-12-06)
- `TW<oid>` is now a bit set, one bit per USEWITH handler (`actions.usewith_bit`, `trig_check`): a registration is `BitGlobal(TW,1<<(k-1),2)`, every reader is `BitCheck` (handler guard, `usewith_entry`, the `W<oid>` replies, the `usewith<oid>` root). D2RG32's init and S1467D22 now set all four bits (TW2974 = 15); handler 1 is still `TW = 1`, so the DS1 scenarios that set TW directly are unchanged. DS2's largest object has 16 USEWITH handlers (limit 31).
- Why the door had no item dialog: door 2974 is not placed in region 0x32 (only in test region 0xff). It is tapestry 2973 TRANSFORMed (GPL 146@0x04f0, `REQUEST(9, gname[7], NAMETONUM(name(-2974)), 1)` in the tapestry's USE dialog S1467D22), which was a TODO ("TRANSFORM of a computed object"). Now `actions._transform_clicked` clears TU/TK2973 and records `ctx.click_host[2974] = 2973`; bafbuild hosts 2974's click handlers (W entries, fallback, USEWITH and LOOK blocks) in the tapestry's info point script D2RG3212 (redo pass for handlers built before the dialog drained; worker deltas carry `click_host`). W2974 gets the four item replies and [Use/Look].
- `tests/scenarios/ds2_ward_door.json` now plays it through clicks: arm the tapestry's USE (D2RG32's init does it at a later story state; set directly), click it, then four clicks with the items → W2974 → [Use <item>] → each ward bit, then [Use/Look] → S13739D1 → Yes → D2RG43. PASS (69 s).
- Follow-up fixes (2026-12-07), found by diffing the DS1 output against main after `usewith_infopoint` failed: (1) `bafbuild.start_dialog` seeded `_click_owner` for every chunk with a REQUEST(9, ..), so script dialogs got one identical copy per clicked object (the well's S137A2F8 became S137A2F9; GPL 8's wardrobe/chest dialogs 4 copies each). It now seeds it only when a REQUEST(9, gname[6|7], ..) is reachable from the dialog's start (`core.reads_reg_from(..., hit=)`). (2) `ArmSets` (`_ARM`) and `drop_dead_sets` (`_SET`) did not know `BitGlobal`: every arm block repeated the bit ORs (+2650 DS1 lines) and a BitGlobal between two equal SetGlobals kept both (14 duplicate GN resets in D1RG2A/2D). Now DS1 dialogs differ from main only by the Global->BitCheck / SetGlobal->BitGlobal rewrite, and DS1 objects with several registrations get all of them (TW1555 in D1RG0D was 2 only: handler 1 never ran; also TW1260/1261 in D1RG23, D1RG03, D1RG06, D1RG0B).
- Sites (`todo_summary.py`, group: USEWITH registrations / TRANSFORM of a computed object): DS1 1594 -> 1594 (4272 lines, unchanged); DS2 4569 -> 4575, all six new sites in door 2974's handlers, which were not translated at all before (its LOOK's `REQUEST` at GPL 137@0x0308, and the PW dialog calls of S13739D1 / S137543D / S1375DEB / S137B422).
- The door's LOOK with wards on still has the `REQUEST(24, ..)` TODO at GPL 137@0x0308: already filed as [ds2-ward-door-look](/tasks/ds2-ward-door-look.md).
