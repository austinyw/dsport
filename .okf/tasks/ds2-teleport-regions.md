---
type: task
title: 'DS2 travel: TELEPORT to another region and the few exits'
description: 'The DS2 build has 14 exits for 19 areas and 515 TODO lines "TELEPORT to region N": DS2 moves between regions by script; translate those into area transitions.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/actions.py, tools/exits.py, tools/build_game.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel between regions

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `exits.region_exits` finds only 14 exits in the 19 DS2 areas (DS1: 50 in 32), and the translator leaves 515 `TELEPORT to region N` lines as TODO (e.g. D2RG01.baf GPL48@0x0139 `TELEPORT(name(-133), 255, 20, 20, 1)`; region 255 is the scratch region, as in DS1).

## Do
- Read how DS2's region travel works (move-box handlers that TELEPORT the party to another region, vs DS1's travel boxes that `exits.py` reads).
- Translate a party TELEPORT to another built region into a GemRB area move (LeaveAreaLUA / an ARE exit), with an entrance at the target cell; keep 255 as "remove from play".
- A scenario walking from the start area (D2RG32) to a neighbour.

## Done when
Every DS2 region the GPL travels between is reachable in the built game, proven by a scenario.

## Progress (agent, 2026-12-03): exits found, scenario not passing yet
- **How DS2 travels:** most region exits are MAS move boxes whose handler sets lnum[5..7] (region, x, y) and CALL_LOCALs a shared routine ending in `TELEPORT(32766, lnum[5], lnum[6], lnum[7])` (GPL 137@0x0c03/0x0cd0 -> @0x0dc6, the Tyr gates). `exits.handler_teleport` read only a constant TELEPORT in line, so it missed them; it also read `TELEPORT(32766, lnum[11], ...)` as region 11 (now: the region must be a literal).
- **Done:** `exits.handler_teleport(..., follow=True)` (DS2 only: `build_game.translate_game` and `bafbuild` pass `game == 'ds2'`) walks the handler's paths (both IF branches, into CALL_LOCAL, with lnum constants) to the first party TELEPORT with a known destination. DS2: 66 exits (was 14). DS1: identical (checked with region_exits over all DS1 regions); DS1 with follow would get 28 more, filed as [ds1-exits-follow-calls](/tasks/ds1-exits-follow-calls.md). The translator already resolves those TELEPORTs (it follows calls with the lnum values): D2RG01's exit dialog S0304D5A ends in `LeaveAreaLUA("D2RG32",...)`.
- The 515 TODO lines of the gaps table are mostly not travel: the example `TELEPORT(name(-133), 255, ...)` is an object sent to storage that comes back later.
- **Exit graph by exits alone** from region 50: 1, 50, 54, 55, 59. The other regions are entered by TELEPORTs in USE/talk handlers and dialogs: filed as [ds2-region-reachability](/tasks/ds2-region-reachability.md) (table of GPL offsets per region).
- **D2RG32 -> D2RG01 (west gate, GPL 137@0x0cd0)** is guarded by `obj_special(0x25).32 > 4`: DS2 field 32 is the walker's facing (0-7; move-box handlers test it, e.g. GPL 268 `== 5/6/7`, GPL 23 sets it to RAND(2)+3), untranslated, so the exit script skips its body. Noted in [ds2-gpl-field-map](/tasks/ds2-gpl-field-map.md).

## Done (agent, 2026-12-03, second session): scenario `ds2_travel` passes
- **Route:** D2RG32's south gate (Exit1, MAS box tiles 70-79 x 96, GPL 137@0x0c03) -> region 59 (D2RG3B), the Tyr caravan. It is guarded by `(gnum[84] & 1) > 0` (set by `gnum[84] = gnum[84] | 1` just before), which the translator could not express: the gate always showed "The gates are locked."
- **Translator:** bit tests and sets on a global. `core._bit_test`: `(v & k) > 0 / != 0 / == 0` (and `== k` for one bit) -> `BitCheck`; `core.bit_set_actions`: `v = v | k` / `v = v &~ k` -> `BitGlobal(name,"GLOBAL",k,2|4)` (GemRB BitOp OR/NAND; new action 409 in `gemrb/override/action.ids` and `gen_ids.EXTRA_ACTIONS`, which also gains the missing 408). An unknown old value turns STALE in scripts (the next test cuts to a resume block reading the new value; without that the gate tested the block's entry value and still showed "locked") and OPAQUE in dialogs.
- **Blowup guard:** with the bit tests translatable, the S143 travel menu's reply alternatives (gnum[23] tests) made `DlgBuild.exclusive_alts` build formulas of 100k+ characters (16 GB, killed). `exclusive_alts` now raises TooBig past `MAX_EXCLUSIVE` = 256 alternatives, so the driver retries without forks.
- **Scenario `ds2_travel`** (partial build `build_ds2.py ab 32 1 3b`): start by the gate with GN084 = 1 and GN029 = 7, click the exit, dialog S137850D "A caravan is ready to leave Tyr", Yes -> D2RG3B, GN084 = 2. GN029 = 7 skips DS2's copy-protection quiz (GPL 331, "the Nth word on page ..."), which Yes otherwise asks first.
- A move into a travel region does not use it: the scenario clicks it (as DS1's `exit_side_effects`), which is probably why the earlier D2RG01 try never ran the exit script with the encounter off.
- Left for other tasks: the D2RG01 -> D2RG32 exit (dialog transition actions not running, encounter S045D078) is [ds2-d2rg01-exit-encounter](/tasks/ds2-d2rg01-exit-encounter.md); the west gate's facing test is in [ds2-gpl-field-map](/tasks/ds2-gpl-field-map.md); every region's reachability is [ds2-region-reachability](/tasks/ds2-region-reachability.md); the first-visit line half of [ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md) now has its translator support.

## Earlier try (first session): D2RG01 -> D2RG32
Scenario tried (partial build `build_ds2.py ab 32 1`, ~15 min): start D2RG01 at (5850,4224), `do` MoveToPoint([6090.4224]) into Exit0 (poly x 6048-6141, y 4080-4368; Player1 reached (6088,4230)), dialog S0304D5A, `continue`, `until` AreaCheckObject("D2RG32",Player1). Results:
- With D2RG01's scripts as built, the exit dialog opens and the chosen transition 15 holds the LeaveAreaLUA, but the harness reports "trace var mismatch" (its actions never ran) and dialog S045D078 opens next: the NOORDERS handler of object 3508 (GPL 45@0x0a46 -> loop PN3508_1, `ObjectActionListEmpty(Player1)` -> StartDialogOverride S045D078) takes over. The party stays in D2RG01.
- With pre_globals `PN3508_1 = 9` (loop off) the exit script never runs at all, also with the party deselected (GameSelectPC(0,0)) and with a party `move`. Not understood: check `InfoPoint::CheckTravel` (Map::UseExit returns early on CT_SELECTED / CT_GO_CLOSER) and whether the exit only fired before because the encounter dialog changed selection. `DS_AREA = 1001` (init skipped) does not stop the encounter.
- Look next at why the transition's actions do not run (compare DS1 `exit_side_effects`, which works the same way), then the encounter interplay.
