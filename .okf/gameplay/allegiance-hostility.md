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

## Mind: the AI disposition (2026-12-01, task [setrecord-disposition](/tasks/setrecord-disposition.md))
- DS's combat record +0x1E (GPL field 75, "mind"; yuan-ti `dsun-exe-reference.md` "The AI", `8053:000E`, `612E:0BAD`) is what the AI does on its turn once no condition (afraid, berserk, confused) overrides it. Only two values change anything: **1 flees** (no attacks, spells, psionics; moves away from its target) and **8 stands by** (skips its turn). Every other value fights: 2 (most monsters), 0, 4, 10, and 9, which scripts write alongside `REQUEST(18, x, 2)` + HUNT (GPL 171) and GPL 42 also uses as a marker it tests later. Shipped DS1 records: 2 for 226, 1 for 13 civilians, 8 for 15 bystanders, 4 for 13, 10 for 2.
- The CRE's default script (slot 0x268) now follows the record's mind (`actions.mind_script`): 1 → `DSFLEE` (`gemrb/baf/DSFLEE.baf`: `See(NearestEnemyOf(Myself))` → `RunAwayFrom(…,45)`), 8 → none, else `DSCOMBAT`.
- `SETRECORD obj.75 = v` and `obj_special(n).75 = v` (also `.72.75`, the same object) → `ForceAIScript("<script>",<obj>,7)` (`actions.mind_actions`; "NONE" for 8; action 405 added to `action.ids` by `gen_ids.EXTRA_ACTIONS`). ForceAIScript takes its target itself, so unlike an `ActionOverride` it does not clear the target's queue: GPL 172's `.75 = 8` followed by GOXY keeps the walk. Limits: it reaches one object of the script name (TRANSFORM/CLONE copies keep theirs).
- Reads (2026-12-03, [mind-field-read](/tasks/mind-field-read.md)): a write also stores **mind + 1** in a variable (`core.mind_var`): LOCALS `DSMIND` when the object is `Myself` (each copy keeps its own: GPL 42's two villagers DS73/DS73_2 share one dialog), GLOBAL `MD<oid>` for a named object `"DS<oid>"`; other objects get no mirror. `obj.75 == c` (`core.mind_formula`) tests `Global(var, c + 1)`, or also `Global(var, 0)` (never written) when the record's mind is `c`. The record's mind comes from `monsters.json` (`core.MINDS`, filled by `driver.Ctx`; missing = 2 as in `actors.py`); for `Myself` in a talk dialog it is the mind shared by the actors the dialog is set on (`core.DIALOG_SPEAKERS`, set per dialog in `driver.drain`), else the read stays untranslatable. GPL 42 is DS1's only read: both villagers have record mind 1, so both are "Akar" until a write changes it. Limit: a dialog's `Myself` write (LOCALS) and a script's write to `"DS<oid>"` (GLOBAL) of the same creature do not see each other. Scenario `mind_field_read`.

## Arena bout (2026-11-28, task [Arena bout](/tasks/arena-bout-request.md))
- DS gives the party allegiance 4 (a side of its own, nobody's target) for the bout. GemRB has no such side for PCs, so the party stays PC; Celgor (DS allegiance 1) becomes ALLY and his foes ENEMY, and `DSCOMBAT` makes them fight each other (each other's nearest enemy; the party is behind the closed pen gate).
- The bout's monsters are not hostile by their own record: the FIGHT part of ARENA_BOUT has to turn them (scenario `arena_opening`, `Allegiance("DS171",255)`).
- A death test over several copies of one object: `GlobalGT("SPRITE_IS_DEAD<name>","GLOBAL",n-1)` (GemRB increments the death variable per death; `Dead("<name>")` is true after the first).
