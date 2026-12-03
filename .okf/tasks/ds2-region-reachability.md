---
type: task
title: 'DS2 travel: reach the regions no exit leads to'
description: 'After ds2-teleport-regions, MAS move-box exits connect only regions 1, 50, 54, 55, 59 from the start; the other 14 built regions are entered by party TELEPORTs in USE/talk handlers and dialogs (some with computed destinations). Check each translates, and prove it by scenario.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/ds2-teleport-regions.md]
touches: [tools/translate/actions.py, tools/exits.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel: reach the regions no exit leads to

**Opened (agent, 2026-12-03):** from [ds2-teleport-regions](/tasks/ds2-teleport-regions.md). `exits.region_exits(follow=True)` finds 66 DS2 exits (MAS move boxes whose handler teleports the party elsewhere). Their graph from the start region 50: 50 -> 1, 59; 1 -> 50, 54, 55; 54 <-> 55; 59 -> 50. So by exits alone 1, 50, 54, 55, 59 are reachable; 51-52, 56-58, 60-63, 65-69 are not (53 and 64 have no region file).

The party TELEPORTs into those regions (GPL chunk@offset, first per chunk; from a scan of every GPL chunk, `TELEPORT(32766, <literal region>, ...)`):

| Region | Lines | Where |
|---|---|---|
| 51 | 6 | 74@0x122a (gnum[52], gnum[53]), 100@0xd4, 185@0x943, 218@0xace |
| 52 | 2 | 100@0x264, 313@0x62e |
| 56 | 62 | 30@0x1477, 81@0x586 (a 50-way random drop), 83@0xb5c, 268@0x3ce |
| 57 | 23 | 79@0x11ac, 96@0xa9f, 268@0x252, 287@0x963, 292@0x112 |
| 58 | 30 | 82@0xdba, 95@0x2b1, 96@0xaba (the region 58 maze, dispatched on lstr[0]), 269@0x31d |
| 60 | 2 | 74@0xc14, 313@0xaba |
| 61 | 4 | 218@0x689, 222@0x913 |
| 62 | 12 | 163@0x539, 187@0x290, 191@0x1f80, 200@0xc92, 210@0x645, 211@0x5c, 218@0x7d1, 228@0x603 |
| 63 | 10 | 163@0x4d8, 187@0x1ca5, 188@0x31e, 189@0x39c, 200@0xf39 |
| 65 | 2 | 119@0x55c, 163@0x323 |
| 68 | 2 | 20@0x76b, 124@0x9b4 |
| 69 | 4 | 327@0x2c2 |
| 66, 67 | 0 literal | only computed: 119@0x547 and 163@0x27a TELEPORT(32766, lnum[0], lnum[1], lnum[2]) (the tapestries, GPL 163: lnum set per COMPARE case on the used object), 137@0x1069 (lnum[5..7], the travel routine) |

## Do
- Full DS2 Stage A; for each row, find the translated line (dialog .d or .baf) and check it is a `LeaveAreaLUA`, not a TODO. Fix the translator where the destination is computed but static on the path (gnum[52]/gnum[53] set just before, e.g. GPL 163@0x60-0x7c).
- A scenario per newly reachable link that is not a plain exit (e.g. the region 50 tapestry to 59/66).

## Done when
Every built DS2 region is reachable from region 50 in the built game, or this file lists why one is not.

## Result (agent, 2026-12-03)
- **Check**: `tools/area_reach.py` (new dev tool) reads a Stage A output (default DS2's) and follows, per area, its yaml's script/actor/region names into CREs, dialogs and scripts, collecting party `LeaveAreaLUA` targets and ARE exits; it prints the graph and the areas the start cannot reach (an over-approximation: conditions are ignored). Every built region already had translated `LeaveAreaLUA` lines into it, including the computed tapestry (GPL 163@0x027a: lnum[0..2] per COMPARE case, dialogs branch so each path is static) and travel-routine destinations (GPL 119@0x0547, 137@0x1069). Before this task it reached 11/19 from D2RG32.
- **Blocker 1, walker facing**: DS2 field 32 (0-7 clockwise from north) gates move boxes; the Tyr west gate GPL 137@0x0cd9 `> 4` was the only way from region 50 to region 1, and so to 54-58. GemRB has no orientation trigger, so `bafbuild.walk_in_facing` gives each move-box handler the directions its boxes can be walked into (wide strip N/S, tall strip E/W, at a map edge toward it) and `core.field_formula` makes a facing test constant when it holds for all or none (`core.F_DS2_FACING`, `WALKER_FACING`). Opens D2RG32 -> D2RG01 (scenario `ds2_west_gate`, PASS) and region 67's portal GPL 20@0x0561. About 40 facing tests in squarish or mid-map boxes stay TODO: [ds2-walker-facing-rest](/tasks/ds2-walker-facing-rest.md).
- **Blocker 2, all-bits test**: the portal needs `(gnum[27] & 15) == 15`; `core._bit_test` now turns `(v & k) == k` / `!= k` for several bits into BitChecks. Region 67 -> 68 is now in the graph (dialog S02098C2).
- **Now 17/19**: D2RG43 (67) and D2RG44 (68, through 67) stay unreachable: the only way into 67, GPL 137@0x050e's stairs, needs the D2RG32 warded door's object field 7 bits: [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). Regions 66 and 67 are not the tapestry's: GPL 163's tapestry goes to 60 (or 59 for name -3008); 66 comes from GPL 119's tunnels in region 65 (lnum[0] = 66 before CALL_LOCAL @0x04e4), 67 from GPL 137@0x058e.
- Scenario `ds2_tapestry` (PASS): USE of D2RG32's tapestry 1908 -> Yes -> D2RG3C (region 60). The other non-exit links (the other tapestries, GPL 119's tunnels) have no scenario; the area graph shows their translated lines.
- Tests: `harness.py --all` 126/126 (DS1; area_object_sight and place_effect passed on rerun); `--all --ds2` 10/12, the two known failures: `ds2_allegiance` (crash after a PC death, [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md)) and `ds2_journal_end` (trace var mismatch at S124BBDB, [ds2-relic-xp-award](/tasks/ds2-relic-xp-award.md)).
