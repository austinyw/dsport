---
type: pattern
title: "Allegiance and hostility"
description: "DS allegiance bits mapped to GemRB EA values and ChangeEnemyAlly, with HUNT as Attack."
status: draft
tags: [allegiance, actions, translator]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
---

# Allegiance and hostility

SET_ALLEGIANCE (REQUEST 18) maps to `ChangeEnemyAlly`; `allegiance_ea` decodes DS combat-record bits to EA (ENEMY 255, ALLY 4, NEUTRAL 128). HUNT maps to `Attack(Player1)`. Scenario `hostile_turn` in D1RG02 checks object 248 is not hostile, plays dialog S0965F81, then expects `Allegiance("DS248",255)` ([Play-test harness](/testing/play-test-harness.md)). Part of [GPL script translation](/translation/gpl-script-translation.md).

## Combat start (2026-11-26, task [FIGHT: start combat at a cell](/tasks/fight-combat-start.md))
- FIGHT still maps to `Enemy()` on the speaker; the fight itself comes from a generic AI script `DSCOMBAT` (`gemrb/baf/DSCOMBAT.baf`, compiled by `build_game.py`): `See(NearestEnemyOf(Myself))` -> `Attack(NearestEnemyOf(Myself))`. Every creature CRE gets it in the default script slot (0x268, `make_cre(default_script=)`); door leaves do not.
- CRE attacks per round (0x53) were 0, so hostile creatures never swung. `make_cre(attacks=)` now takes the number of DS natural attacks, clamped to 1..5.
- `hostile_turn` also expects `CombatCounterGT(0)` and `HPPercentLT(Player1,100)` after the turn.

## Arena bout (2026-11-28, task [Arena bout](/tasks/arena-bout-request.md))
- DS gives the party allegiance 4 (a side of its own, nobody's target) for the bout. GemRB has no such side for PCs, so the party stays PC; Celgor (DS allegiance 1) becomes ALLY and his foes ENEMY, and `DSCOMBAT` makes them fight each other (each other's nearest enemy; the party is behind the closed pen gate).
- The bout's monsters are not hostile by their own record: the FIGHT part of ARENA_BOUT has to turn them (scenario `arena_opening`, `Allegiance("DS171",255)`).
- A death test over several copies of one object: `GlobalGT("SPRITE_IS_DEAD<name>","GLOBAL",n-1)` (GemRB increments the death variable per death; `Dead("<name>")` is true after the first).
