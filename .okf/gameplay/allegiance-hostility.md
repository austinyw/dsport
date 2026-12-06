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

## DS2: the allegiance enum (2026-12-03, task [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md))
- DS2's allegiance (combat +21; DS2 has no mind byte, so it alone decides a creature's side) is a 12-value enum, not DS1's bits (ref/opends `object-formats.md` 2.2, 2.6): 0 party, 1 placed-neutral (civilians, hostile-later villains), 4 friendly, 5 mercenaries, 6 a party-side ally, 7 hostile, 2/3/8..11 monster factions. DS2's hostility matrix (EXE 0x237dd): {0,4,5,6} fight {7..11}; {2,7,8} fight {3,4,6,8..11}; {3,9,10} fight {2,5,6,8,11}; 1 fights nobody.
- `actions.allegiance_ea(a, ctx.game)` (`driver.Ctx(game=)`, `build_ds2` passes `'ds2'`; `actions.DS2_ALLEGIANCE_EA`): {0,4,5,6} → ALLY 4, 7..11 → ENEMY 255, 1/2/3 and anything else → NEUTRAL 128. 2 and 3 neither fight the party nor are fought by it; their infighting with other factions has no IE equivalent (one ally/enemy axis).
- DS2 CREs take their EA from the record's allegiance at build time (`actors.ActorBuilder(ea_from_records=True)`): 65 DS2 records are 7 (DS2 records: 151 are 4, 91 are 1, 22 are 5, 6 are 0, 4 are 6, 1 is 3), and a placed hostile should not wait for a script to turn it. DS1 still builds every CRE NEUTRAL and relies on its scripts.
- Monster-faction infighting (2026-12-04, task [ds2-faction-infighting](/tasks/ds2-faction-infighting.md)): scripts stage it, e.g. GPL 66 (ally 4 = allegiance 3 against three Draxans = 8, with the party), GPL 97 (224 = 8 against 223 = 3, "You will regret interfering!"), GPL 56, 188, 246, 320. A creature of allegiance 2, 3 or 8..11 carries the value in its CRE SPECIFIC (`core.ds2_specific`; `actors.py` from the record, so Surrakina 10 is 3; `actions.ds2_set_allegiance` adds `ChangeSpecifics(obj,v)` to every DS2 SET_ALLEGIANCE / SET_FIELD allegiance, 0 for a non-faction value). For a template object the mark is also mirrored as GLOBAL `FS<oid>` = mark + 1, which its CRE script applies with `ChangeSpecifics(Myself,…)` (`bafbuild.allegiance_blocks`, beside `AL<oid>`): that reaches every TRANSFORM/CLONE copy and a TRANSFORM's new creature, which the translated TRANSFORM creates through an `ActionOverride` on the sender, so behind the rest of the response (GPL 97's `ChangeSpecifics("DS224",8)` runs before 224 exists; the EA reaches it only through `AL224` too). `DSCOMBAT` ends with faction blocks (`tools/dscombat.py FACTION_FOES`): `Specifics(Myself,a)` + `See([0.0.0.0.f])` → `Attack(LastSeenBy(Myself))`; 7 is `Allegiance(Myself,ENEMY)` + `Specifics(Myself,0)`. They come after the plain attack, so a hostile still takes the party first; a NEUTRAL 2/3 (no IE enemies) fights only through them. GemRB's object specifier picks the nearest live match and skips the sender (`Targets::AddTarget` sorts by distance; `Matching.cpp`). Port decisions/limits: 8 does not attack 8 (scripts set whole groups to 8); 2/3 do not attack the party side 4/5/6; a NEUTRAL faction caster does not cast (the spell blocks use NearestEnemyOf). Scenario `ds2_faction_staged` (GPL 97 in D2RG3C).
- DS2 scripts never read the allegiance field (no GPL field 23/74 reads in DS2's GPL), so the `Allegiance()` trigger mapping (`core.ALLEGIANCE_EA`, DS1 field 74) needs no DS2 variant.

## Arena bout (2026-11-28, task [Arena bout](/tasks/arena-bout-request.md))
- DS gives the party allegiance 4 (a side of its own, nobody's target) for the bout. GemRB has no such side for PCs, so the party stays PC; Celgor (DS allegiance 1) becomes ALLY and his foes ENEMY, and `DSCOMBAT` makes them fight each other (each other's nearest enemy; the party is behind the closed pen gate).
- The bout's monsters are not hostile by their own record: the FIGHT part of ARENA_BOUT has to turn them (scenario `arena_opening`, `Allegiance("DS171",255)`).
- A death test over several copies of one object: `GlobalGT("SPRITE_IS_DEAD<name>","GLOBAL",n-1)` (GemRB increments the death variable per death; `Dead("<name>")` is true after the first).
