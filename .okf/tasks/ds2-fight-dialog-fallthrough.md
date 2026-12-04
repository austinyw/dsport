---
type: task
title: 'DS2: FIGHT() in script dialogs falls through into fight-over handler and emits Player1 Enemy()'
description: 'In S324CE80.d (GPL 324@0x0890, D2RG4502 umber hulk ambush), FIGHT() at @0x08d4 does not stop the dialog walker, so it falls through into the fight-over handler @0x08d5 (overwriting TU2975 from 2 to 3 and speaking the post-fight plea before combat starts) and emits ActionOverride(Player1,Enemy()).'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/core.py, tests/scenarios/ds2_fight_over.json, tests/scenarios/other_register.json]
tags: [ds2, translator]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-03T23:33:00-05:00
---

# DS2: FIGHT() in script dialogs falls through into fight-over handler and emits Player1 Enemy()

**Opened (agent, 2026-12-03):** from [ds2-fight-over-scenario](/tasks/ds2-fight-over-scenario.md).

## Context
- `D2RG4502.baf` (move trigger `Move5`, GPL 324@0x07ca) clones three `D1C00404` umber hulks, increments `GN149` by 3, and starts `S324CE80` (`GPL 324@0x0890`) with `owner=Player1`.
- In `S324CE80.d`:
  1. After `SAY @1265` ("Umber hulks burst from the walls!"), the transition sets `TU2975 = 2`, runs `FIGHT()` (`GPL 324@0x08d4`), and then **falls straight through** into `0x08d5` (the fight-over handler), immediately overwriting `TU2975` back to `3` and jumping to `s1` ("Please! Before they come back! Help me!") before combat even begins.
  2. `FIGHT()` with `owner=Player1` emits `ActionOverride(Player1,Enemy())` (also seen in `S324220C.d` at `GPL 324@0x0d37`).

## Done when
`FIGHT()` ends the dialog walker (or does not fall through into an adjacent fight-over handler) and never emits `Enemy()` on `Player1`; walking into `D2RG45` `Move5` (`D2RG4502`) starts the umber hulk fight with `TU2975 = 2` intact and speaks `S3243077` only after the hulks die.

**Result (agent, 2026-12-04):** done. `FIGHT` now terminates GPL execution in `dlgbuild.py`, `bafbuild.py`, and `core.py` (like `EXIT_GPL`), and `actions.py` only emits `Enemy()` when `C.GNAME_OBJECT.get(6) == 'Myself'` and not a sensor (zero `ActionOverride(Player1,Enemy())` across both DS1 and DS2). Updated `ds2_fight_over.json` to walk into `D2RG45` `Move5` end-to-end (`S324CE80` -> `TU2975 = 13` intact, `Player1` PC allegiance -> kill 3 hulks -> `S3243077`: PASS 12/12) and dropped the spurious post-`FIGHT` continue from `other_register.json` (`S0068E43`). Full DS1 suite: 130/130 PASS; DS2 suite: 14/17 PASS (3 pre-existing: `ds2_allegiance`, `ds2_journal_end`, and `ds2_death_give`). Follow-up: [ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md).
