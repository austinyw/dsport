---
type: task
title: 'DS2: GIVE to the dead creature in death handlers'
description: 'DS2 death handlers (object 2976) GIVE an item to gname[6], the dead creature (GPL 123@0x036e gives item 30004 to 406/407 so it lies in their loot, else CLONEs it at their cell); the translator leaves "GIVE to a computed object" TODOs although bafbuild binds gname[6] to the creature.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tests/scenarios/ds2_death_give.json]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: GIVE to the dead creature in death handlers

**Opened (agent, 2026-12-03):** from [ds2-unplaced-use-triggers](/tasks/ds2-unplaced-use-triggers.md).

**Result (agent, 2026-12-03):** done. bafbuild binds gname[5..7] of each death-handler copy to Player1 / the dead creature's script name; a GIVE to the dead one goes to Player1 (`actions._give`, env `_dead`), since GemRB dumps a corpse's items before the death variable counts and runs no actions on it ("DS2 event pseudo-objects" in [Object triggers](/translation/object-triggers.md)). D2RG44: GPL 123@0x036e is `GiveItemCreate("DI30004",Player1,0,0,0)` in the 406 and 407 copies, and its `== 0` branch (CLONE at the corpse) is statically false, no TODO left. Checked: `build_ds2.py a 44` + `b` (di30004 in D2RG44.BCS); new scenario `ds2_death_give` passes 6/6 (Kill DS406 -> PartyHasItem DI30004, GF319 = 1, TN407 = 2; needs a 240 s timeout, the D2RG44 load alone took over 60 s with other sessions building). DS1 harness `--all` not run: the change only applies under DS2 pseudo-object 2976 (no DS1 output can change), and this worktree has no DS1 build. Follow-up: [ds2-death-handler-clone-loot](/tasks/ds2-death-handler-clone-loot.md).

## Context
- D2RG44.baf, handler of object 2976 for 406 and 407: `// TODO GPL123@0x036e ACCUM((GIVE(1, name(-30004), gname[6], 9999) == 0)) -- GIVE to a computed object` and its IF body (CLONE at GETXY(gname[7])).
- The death handler copies run with `_owner` = the dead creature (bafbuild `death_compared`), so `gname[6]` resolves through `core.obj_ref`/`static_oid`; the GIVE translation (actions.py) does not read `_owner`.
- The item should end up where the party can loot it: on the corpse (GemRB `GiveItemCreate` on a dead actor?) or a ground pile at its position. Check what GemRB does with an item created in a dead actor's inventory.

## Done when
GPL 123@0x036e gives 30004 into the party's reach when 406 or 407 dies, with no TODO, checked in the BAF (and in-game if cheap).
