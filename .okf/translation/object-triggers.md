---
type: architecture
title: "Object triggers"
description: "How GPL CREATE_*_TRIGGER registrations and their handlers run in GemRB."
status: draft
tags: [triggers, bafbuild, dispatch]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
  - id: git-b2d90a8571082e81dd9874820cad78d59b14f9af
    resource: git:b2d90a8571082e81dd9874820cad78d59b14f9af
    last_modified: 2026-11-24T04:08:20Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-4933
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:4933
    last_modified: 2026-11-24T05:28:40Z
---

# Object triggers

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/scriptable-hierarchy.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Engine/Triggers.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

- GPL trigger kinds (N, L, A, K, U, W, P) map to SetGlobal slots, generating `T<k><oid>` globals. The events are NOORDERS, INLOS, NOTINLOS, ATTACK, LOOK, USE, USEWITH and PICKUP. Dispatch blocks live in the `DS<oid>` creature script or the area script (`bafbuild.py`, `actions.ENTITY`) ([Actor conversion](/conversion/actor-conversion.md)). Handlers are split into resumable units ([Script resumable handlers](/translation/script-resumable-handlers.md)).
- Move-tile and move-box triggers become ARE proximity regions with `<AREA><nn>` handler scripts ([Area conversion](/conversion/area-conversion.md)).
- USE/LOOK on non-actor objects become ARE info points over the sprites, run on click arrival (USE if set, else LOOK), with TODOs for failed cases (`object_boxes`, `use_point`, `click_guard`, `CLICK_ORDER`). Each info point sets `INFO_USEPOINT` (`0x400`, `_TRAP_USEPOINT` under `HasNoNPCFlag = 1`) and a walkable `use_x`/`use_y` (nearest SR 1/3 cell outside the polygon with a 16 px feet-circle margin so the PC stands beside the object instead of covering it and blocking repeat clicks), so clicking from afar issues native `TriggerWalkTo` and the script fires on `WalkedToTrigger([ANYONE])` + `ObjectActionListEmpty(LastTrigger)` + `Range(LastTrigger,5)` (2026-11-29, [nextto-adjacency](/tasks/nextto-adjacency.md)). Objects that also have USEWITH use a `-2.5` fallback block to route no-item arrival to `UW<oid> = -1`. The box is the object's own OJFF sprite rectangle only, not the floor art around it: the D1RG29 well (`Obj1250_0`) covers the red-sphere fountain sprite exactly, while the dark basin around it is background tiles and the water arcs are separate unscripted objects (10466-10468), so neither is clickable (2026-12-02, [well-box-vs-art](/tasks/well-box-vs-art.md)).
- USE/LOOK on creatures with no talk handler become their dialog ([Creature dialogue](/gameplay/creature-dialogue.md)).
- USE/LOOK on creatures that also talk (2026-11-28, task [Talkers with USE/LOOK handlers](/tasks/creature-talk-and-use.md)): the handler is a `DS<oid>` block guarded by `UC<oid>` (`bafbuild.uc_var`: U = k, K = 100 + k) that resets it; the `usewith<oid>` root (below) also offers `[Use]` (`TU<oid> = k`) / `[Look]` (`TK<oid> = k` and `TU<oid> = 0`) replies that set `UC<oid>`, and is built for such talkers even with no USEWITH handler. Verified by `talker_look` (Toonuu, 193). In DS1 this covers objects 85, 1364 and 193 (all LOOK).
- Reported done as of 2026-11-24 ([Dark Sun port to GemRB](/project/darksun-port-project.md)).

## USEWITH: item-gated replies
User decision: [Click interaction model](/decisions/click-interaction-model.md). Built in `bafbuild.py` (`write_usewith_dialogs`, called by `build_game` after `translate_inits`); verified by `usewith_creature`, `usewith_object`, `usewith_infopoint` (2026-11-24).
- `USEWITH(a, b)` is symmetric ("use a with b"); `core.usewith_pair` normalises it to (target, item) when exactly one side is a converted item. Registrations set `TW<oid>`.
- **gname[7] is the registration's first object** (task ds2-temple-statues, 2026-12-03): in a USEWITH handler registered with the item first, the translator binds gname[7] / `obj_special(0x27)` to the item (`_usewith_item`: `actions._register` records the first argument in `ctx.usewith_first`, `bafbuild` sets it, `core.field_obj`, `core` object ids, `actions.owner_id` and `actions._item` read it); registered with the target first, gname[7] stays the owner. Evidence: DS2 GPL 124@0x02c1 is the statues' LOOK and USEWITH handler at once: `COMPARE(obj_special(0x27).0)` against statues 3093-3096 prints the description (LOOK), else `TAKE(32767, obj_special(0x27).0, 32766, 9999)` takes the relic and counts gnum[77]; DS1 GPL 83 compares gname[7] with the gems 1347-1352 used on sockets 1341-1346; DS1 GPL 143 (gem 1081 given to creature 88) tests `obj_special(0x27).74` (allegiance), so there gname[7] is the creature.
- Handlers are BCS blocks in the object's script (`DS<oid>` for actors, the info point's `<AREA><nn>` otherwise), guarded by `UW<oid> = k` (k = handler number) and ending with `SetGlobal UW<oid> 0`. The dialog replies only set `UW<oid>`; the script runs the handler after the dialog closes (handler dialogs start as Player1 via `StartDialogOverride`).
- Actors: a root state `usewith<oid>` is inserted first into every dialog the object can have (talk dialog, USE/LOOK click dialogs), or written as `W<oid>` and assigned in the ARE if it has none. Its trigger: `Name("DS<oid>",Myself)`, `!RealGlobalTimerNotExpired("DW<oid>")`, and `TW<oid>=k AND PartyHasItem(item)` for some handler. `[Talk]` sets the 3 s `DW<oid>` timer and `StartDialogNoSet(LastTalkedToBy)`, so the normal root shows; `[Leave]` sets the timer too.
- **Shared dialogs need `Name(..., Myself)`**: doors 2151 and 2152 share their USE dialog G1380362, so both roots `usewith2151`/`usewith2152` sit in it. Without the speaker check, clicking 2151 offered `usewith2152` (the first true root) and its reply ran the other door's handler. GemRB evaluates dialog state triggers on the speaker, so `Myself` is the clicked object.
- Info points: an entry block (order -3) opens `W<oid>` on `Clicked` while the party has a registered item; the U/K click guards also accept `UW<oid> = -1` (the `[Use/Look]` reply), so the normal click still works with the item.
- The harness evaluates triggers in the area context; it replaces `Myself` with the last talk/click target (or a `dialog` step's `"speaker"`) so it picks the same root as the engine ([Scenario format](/testing/scenario-format.md)).

## Sight guard (2026-11-26)
`bafbuild.dispatch_guard`: INLOS/NOTINLOS dispatch blocks also require `CombatCounter(0)` and `!Allegiance(Myself,ENEMY)`. DS runs sight scripts only outside a fight; without the guard a turned-hostile creature's sight handler restarted its dialog mid-combat.

## Invisible sensor hosts for area objects (2026-11-29, task [Sight and attack triggers on area objects](/tasks/sight-attack-area-objects.md))
Placed non-actor objects with `INLOS`/`NOTINLOS`/`ATTACK` triggers get an invisible host actor (`bafbuild.object_points`, `write_sensor_cre`, `host='sensor'`): a CRE (`<AREA><nn>.CRE`, script `<AREA><nn>.BCS`, script name `DS<oid>`) placed at each `etab` placement in that region, nudged off sight-blocking `SR 0/3` cells so `IsVisibleLOS` works. It reuses `NARRATOR_ANIM` (1x1 transparent BAM), carries `DNJ_UNHINDERED` and `IE_VISUALRANGE = 100` (covering DS sight ranges up to 30 cells = 90 search-map units), and adds `STATE_INVISIBLE` on sight-only sensors so they never intercept clicks on the object's info point or door. Unplaced objects (not in `etab` of that region) stay TODO. In DS1 this produces 11 sensor scripts (e.g. `D1RG290F` for well 1250); verified by `area_object_sight`.

## Multi-instance objects (2026-11-26, task [Name-wide object actions](/tasks/name-wide-object-actions.md))
DS addresses every placed copy of an object by its id; 80 objects are placed more than once (519 actors). `actors.add_to_area` names the k-th copy `DS<oid>_<k>` (ARE actor flag 8, AF_NAME_OVERRIDE; name at actor offset 0x0), and `translate/instances.py` repeats every action whose first argument is `"DS<oid>"` once per copy (+74,585 BAF/D lines, mostly object 98's hostility in large dialogs). Not handled yet: single-line `DO ~...~` actions, triggers (they test the first copy only), CLONEd copies.

## DS2 event pseudo-objects 2975/2976 (2026-12-03, task [ds2-unplaced-use-triggers](/tasks/ds2-unplaced-use-triggers.md))
DS2 GPL registers USE handlers (`CREATE_USE_TRIGGER(off, chunk, name(-2975|-2976))`, about 50 registrations in 17 GPL and 13 MAS chunks) on two OBJEX records that only the test region 0xFF places: 2975 "Olive Branch" and 2976 "Tombstone". They are game events, not objects (read from the GPL; DSUN.EXE not disassembled, no disassembler on this PC):
- **2975, fight over.** Registered just before `FIGHT` (GPL 324@0x08cc "Umber hulks burst from the walls!", then the handler: "Please! Before they come back! Help me!"; GPL 58@0x0379; GPL 272@0x0132, whose handler re-registers and fights again while foes are still near). bafbuild: an area latch block (top, `Continue()`) sets `DSFIGHT` = 1 while `CombatCounterGT(0)` and `TU2975` > 0; the handler runs on `CombatCounter(0)` with `DSFIGHT` = 1 and clears it; a bottom block clears a latch no handler took. Proven end-to-end in GemRB (`tests/scenarios/ds2_fight_over.json`, 2026-12-03/04, [ds2-fight-dialog-fallthrough](/tasks/ds2-fight-dialog-fallthrough.md)): walking into `D2RG45` `Move5` (`D2RG4502`) clones three `D1C00404` hulks, opens `S324CE80` which registers `TU2975 = 13` and exits cleanly at `FIGHT()` (no fallthrough into `0x08d5`, no `Player1` `Enemy()`), `CombatCounterGT(0)` latches `DSFIGHT = 1`, and once all clones die `CombatCounter(0)` fires handler 13 (`TU2975` 13 -> 3, `DSFIGHT = 0`, opens `S3243077`).
- **2976, a creature died**, gname[6] (`obj_special(0x26)`) the dead one: GPL 123@0x02a9 drops loot at `GETXY(gname[6])`, GPL 272@0x0025 "As the body of the miner dies...". bafbuild (`death_compared`) makes one copy of the handler per object it compares `obj_special(0x26)` with (COMPARE arms, `==`; the scan stops at the first EXIT_GPL outside an IF), owner = that object, under `GlobalsGT("SPRITE_IS_DEAD<DSn>","DH<chunk>_<off>_<n>")` with `IncrementGlobal` of the DH var: once per death, clones included (GPL 325@0x0cbb counts down the cloned hulks 404; proven in `tests/scenarios/ds2_fight_over.json`: `SPRITE_IS_DEADDS404` counts all 3 clones, `DH325_3259_404` runs 3 times, `GN149` decrements 12 -> 9 and sets `TN5509 = 1`, which object 5509's handler 1 moves to 2 on the next pass, so the scenario checks `> 0`). Limits: deaths before the registration also count; a handler that names no creature stays a TODO. gname[6]/[7] in a copy are the dead one's script name (2026-12-03, [ds2-death-handler-give](/tasks/ds2-death-handler-give.md)); a GIVE to it (GPL 123@0x036e, item 30004 into 406's/407's loot) goes to Player1 instead (`actions._give`, env `_dead`): GemRB drops a dead actor's items once (`Actor::CheckOnDeath`, `IF_DUMPED`) before its death variable counts, and runs no actions on a corpse (`STATE_DEAD` is in `STATE_HELPLESS`, `Map::UpdateScripts` skips it), so an item created in the corpse's inventory afterwards is out of reach. Likewise, `GIVE(32767, 32767, to, corpse)` (moving all corpse loot into a cloned `Body` container such as OBJEX 5158/5152, GPL 123@0x032e and GPL 80@0x00cd) maps to nothing since GemRB already dropped the corpse's items, and `CLONE(...)` inside `ACCUM` folds to its count like `GIVE` ([ds2-death-handler-clone-loot](/tasks/ds2-death-handler-clone-loot.md), `ds2_death_clone_loot`).
