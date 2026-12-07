---
type: task
title: 'DS2: scenario for the D2RG43 portal to D2RG44 (GPL 20@0x0561)'
description: 'area_reach shows D2RG43 -> D2RG44 (S02098C2), and the portal dialog S020FFAE''s bit clear now translates, but no scenario walks through the portal: after the stairs dialog brings the party to D2RG43, jump / LeaveAreaLUA / click steps leave the party frozen at the arrival point, and with a start position GiveItemCreate of the relics left PartyHasItem false.'
status: draft
task_state: done
result: 'ds2_portal_d2rg44 walks D2RG43 Exit1 -> S02098C2 -> D2RG44 (PASS 3/3, 162 s quiet / 222-259 s loaded) from a start with D2RG43''s init skipped; the init freezes all action queues (ds2-d2rg43-init-freeze)'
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

## Suite (2026-12-06)
On ccc6e840 `--all --ds2` gave 23/27: every D2RG44 trip timed out ([ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)). After merging main (dcf77bc6) and rebuilding: 28/28 (`ds2_death_clone_loot`, `ds2_death_give` passed on rerun), `ds2_portal_d2rg44` PASS 259 s, receipt `build/receipt-ds2.json`.

## Done when
A scenario walks the party through D2RG4305 to D2RG44 (from the stairs or from a start position) and passes.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: My own run of ds2_portal_d2rg44 did not pass: all three expects held, but the D2RG44 trip finished at 399.99 s of the 400 s scenario timeout (17 GemRB instances running), so the run ended in `timeout`. The author's 222 s/259 s passes were on a lighter machine. Either rerun it on a quiet machine to show a pass, or give the D2RG44 load enough timeout margin that the scenario passes under the documented load (ds2-d2rg44-load-hang / ds2-temple-creature-script-size). A rerun here was blocked by work/workers.stop.

- check-done-when: fail - My run of `harness.py ds2_portal_d2rg44` reported `FAIL  expects 3/3, 403s, end: timeout`: the party reached D2RG44 at t=399989 ms, 0.3 s before the 400 s timeout, and the stop file blocked a rerun.
- check-scenarios: pass - The scenario clicks the region at (4632,1752), which opens S02098C2 through the translated D2RG4305 script, then takes transition 31 with `continue`; the final expect checks the area change to D2RG44, not a value the scenario set (only the relic expect reads back setup items, as a precondition).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new `ds2_portal_d2rg44.json`; no existing scenario changed.
- check-todo-delta: n/a - The branch changes no translator or script-patch file, only one scenario plus task and pitfalls notes.
- check-followups: pass - The new `ds2-d2rg43-init-freeze` task covers fixing the D2RG43 init freeze so the scenario can start from the stairs, which this task's "Done when" does not require since it accepts a start position.

### Quiet rerun (2026-12-07)
Reran `harness.py --ds2 ds2_portal_d2rg44` with no other GemRB running: `PASS expects 3/3, 162s, end: steps done` (run `20261207-010303-ds2_portal_d2rg44`, 238 s under the 400 s timeout). Existing `build/receipt-ds2.json` (28/28 passed) still matches the unchanged game/tests.
