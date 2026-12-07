---
type: task
title: 'DS2: scenario for the D2RG43 portal to D2RG44 (GPL 20@0x0561)'
description: 'area_reach shows D2RG43 -> D2RG44 (S02098C2), and the portal dialog S020FFAE''s bit clear now translates, but no scenario walks through the portal: after the stairs dialog brings the party to D2RG43, jump / LeaveAreaLUA / click steps leave the party frozen at the arrival point, and with a start position GiveItemCreate of the relics left PartyHasItem false.'
status: draft
task_state: needs-user
result: 'ds2_portal_d2rg44 walks D2RG43 Exit1 -> S02098C2 -> D2RG44 (PASS 3/3, 222 s) from a start with D2RG43''s init skipped; the init freezes all action queues (ds2-d2rg43-init-freeze)'
parent: ds2-ward-door-stairs
priority: 3
size: S
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tests/scenarios, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [ds2, harness]
verify: [ds2_portal_d2rg44]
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

## Result (agent, 2026-12-06)
`tests/scenarios/ds2_portal_d2rg44.json`: start D2RG43 [4632,1830] with `pre_globals` DS_AREA = 1067, `globals` GN027 = 15 and the four relics as `start.items`; click (4632,1752) opens S02098C2, `continue` takes transition 31 (no L020F flag, no DS190), the party arrives in D2RG44. PASS 3/3 in 222 s with 7 GemRB instances running.
- **Why the earlier tries failed**: D2RG43's area init (it runs whenever DS_AREA != 1067, so after the stairs and after a `start` there) leaves every action queue in the area stopped: a `SetGlobal` sent through `ExecuteString` with slot 0 or 1 never ran, `GiveItemCreate` added nothing (Player2's slots identical before/after), `GamePause(0)` did not help, while `expect` triggers worked. With DS_AREA = 1067 preset, the same steps work. Cause and fix: [ds2-d2rg43-init-freeze](/tasks/ds2-d2rg43-init-freeze.md); pitfalls entry updated.
- **The trip to D2RG44** is the known slow load ([ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)): with 13 GemRB instances running, two runs stalled loading D2RG44's actors (run.log ends at `Found 'DS427.bcs'`) until the 120 s, then 400 s timeout; hence `"timeout": 400` and a 300 s `until`, as ds2_journal_end (360 s).

## Needs user (2026-12-06)
The scenario passes alone (222 s with 7 GemRB instances; `--prove` PASS in 316 s, `build/prove.json`), but `harness.py --all --ds2` on ccc6e840 gave 23/27: every scenario that travels to D2RG44 timed out in the parallel run and on the rerun (`ds2_portal_d2rg44` 402 s / 328 s, `ds2_journal_end` 402 s / 363 s, `ds2_death_give` 282 s, `ds2_death_clone_loot` 243 s / 282 s; `ds2_allegiance`, `ds2_door`, `ds2_west_gate` flaky). That is [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), which fails on main the same way; this branch changes no game file.
- **Question**: merge now with `finish --force` (adds a fourth D2RG44 scenario to that known failure), or wait until ds2-d2rg44-load-hang lands and finish then (the branch is committed and kept)?

## Done when
A scenario walks the party through D2RG4305 to D2RG44 (from the stairs or from a start position) and passes.
