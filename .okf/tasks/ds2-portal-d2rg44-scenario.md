---
type: task
title: 'DS2: scenario for the D2RG43 portal to D2RG44 (GPL 20@0x0561)'
description: 'area_reach shows D2RG43 -> D2RG44 (S02098C2), and the portal dialog S020FFAE''s bit clear now translates, but no scenario walks through the portal: after the stairs dialog brings the party to D2RG43, jump / LeaveAreaLUA / click steps leave the party frozen at the arrival point, and with a start position GiveItemCreate of the relics left PartyHasItem false.'
status: draft
task_state: proposed
parent: ds2-ward-door-stairs
priority: 3
size: S
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tests/scenarios, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [ds2, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: scenario for the D2RG43 portal to D2RG44 (GPL 20@0x0561)

**Opened (agent, 2026-12-04):** from [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md), whose `tests/scenarios/ds2_ward_door.json` stops at the arrival in D2RG43.

What the portal needs (`D2RG4305.baf`, region `Exit1`, travel type, poly 4560-4704 x 1728-1776, no destination, so `Map::UseExit` runs the script once the party clicked it): `GN027` bits 1/2/4/8 and either the four relics `DI30000`-`DI30003` carried or the relic creatures `DS30000`-`DS30003` in the area; the all-carried block opens `S02098C2`, whose reply sends the party to D2RG44. Without the hammer it opens `S020FFAE` (bit clear of GN027, no travel).

Tried (2026-12-04), all failed:
- After the stairs dialog (`S13756C4` Yes, which runs `FadeToColor` and `LeaveAreaLUA` per PC): `{"jump"}`, `LeaveAreaLUA("D2RG43",...)` per PC (`who` 1-4), `ActionOverride(PlayerN,JumpToPoint)`, `MoveViewPoint` — the party stays at the D2RG43 arrival (1704,4248), even 5 s later, and the click fails "off screen" with the view at (1656,4152).
- Start position D2RG43 [4632,1830] with `GN027` = 15: the party stands by the exit and the click works, the script runs (the no-hammer branch: Player5/6 `ActionOverride` errors), but `GiveItemCreate("DI3000x",PlayerN,0,0,0)` (with or without `who`) left `PartyHasItem` false. In a plain new game (no start position) the same gives work.
- Suspects: the stairs reply's `FadeToColor([1.0],0)` (no FadeFromColor) or another blocking action left in the PCs' queues; for the start-position case, the pregen party's inventories.

## Done when
A scenario walks the party through D2RG4305 to D2RG44 (from the stairs or from a start position) and passes.
