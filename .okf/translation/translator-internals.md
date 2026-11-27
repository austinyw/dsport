---
type: architecture
title: "Translator internals"
description: "How the GPL translator turns talk handlers, MAS inits and trigger handlers into .d/.baf: symbolic execution, variables, guards, units, limits and current numbers."
status: draft
tags: [translator, gpl, dlg, baf, internals]
resource: tools/translate/
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §4 (removed; content moved here)"
---

# Translator internals

Overview and action mapping: [GPL script translation](/translation/gpl-script-translation.md). Semantics lessons: [GPL semantics](/translation/gpl-semantics.md). Engine rules it relies on: [GemRB practicalities](/engine/gemrb-practicalities.md).

## Dialogs (`dlgbuild.py`)
- `gplir.py` decodes chunks to Instr objects with expression tuples.
- `dlgbuild.py` symbolically executes a talk handler from its MAS `CREATE_TALKTO_TRIGGER(off, chunk, name(-oid))`: text runs → NPC states; `MENU` → replies, with entry flags → transition triggers; dynamic IF/RAND → conditional transitions or ordered root states.
- Static environment + widening (3 variants per location). Widening keeps variables written by the pending (incoming, not yet executed) actions. Root pre-actions are carried into the root state's exits (`carry`). Budgets: 1500 states, 100k runs.
- Output: `work/ds1/src/dlg/<DLG>.d`; header comments name the GPL origin and list that dialog's TODOs. Strings go to `text/strings.tra` (@ids in first-use order; [TRA string tables](/pipeline/tra-string-tables.md)). `@id` in an action argument becomes a strref at compile time.
- DLG names `G<chunk 3d><offset 4X>`, assigned through the ARE actor dialog field. TODOs (with the GPL text) go to `work/ds1/src/todo/todo_rgnXX.txt`.
- **Untranslatable conditions** are assumed true, except an *exit guard*: an `IF` whose THEN body runs straight into `EXIT_GPL` (no text, no control flow; `dlgbuild.exit_guard`). Those are assumed false. Talk handlers open with guards like `IF RANGE(..) > 8 EXIT_GPL` or `IF obj.74 == 2 EXIT_GPL`; assuming them true lost 21 whole talk handlers as "no text" (fixed 2026-11-26, scenario `guarded_talk`). The only no-text handler left is the LOOK of object 2639 (GPL 200@0x0909), a bare `EXIT_GPL`.
- Current (2026-11-26): 152 talk dialogs, 20,800 states, 1,114 TODOs; 8 too big (incl. the Announcer G0040001, the healer G0120064 and G1840007), 4 hit recursion. The largest DLG is 1.6 MB (G2110001).
- Known stale reads (dlint): 18 in G0260001 (fortune teller; a self-looping state over a computed value) and 1,274 in G2110001 (merchant item menus; the conditions come from inside reply functions). Everything else is clean.
- Top TODO kinds: UNBLOCK_CELL, MUSIC_LEVEL, CLONE at a computed cell, conditions on object fields, GIVE/TAKE items, other REQUEST codes, assignments not expressible (SEARCH, NAMETONUM, RAND).

## Variables and objects
- gflag n → `GF%03d`, gnum → `GN%03d`, locals → `L<chunk>F<n>`/`L<chunk>N<n>` (all GLOBAL scope).
- A gstr assigned exactly one constant anywhere (`core.scan_constants`, e.g. MAS 99 sets gstr1 "What do you say?", gstr5 "Goodbye.") is inlined at translation time. Other gstr/lstr → tokens `<GSnn>` set by `SetToken("GSnn",@id)`.
- **gstr2 = "END", gstr3 = "CLOSE" are text-window control markers**, printed 2,700 times. "END" ends the text state (page break); "CLOSE" is ignored.
- Object `name(-id)` → `"DS<id>"`. In dialogs gname 5 → `LastTalkedToBy`, 6/7 → `Myself`. Registers: 0 mode, 1-3 GETXY cell, 4 region, 5 active party member, 6/7 the trigger's object, 8 OTHER (VM 0x363), 9 time, 10 money, 11 THING, 12 OTHER1 (VM 0x361, SET_OTHER's result; ref/opends gff-data-reference).
- **Script-set object registers** (`core.set_register`, 2026-11-26): `SET_OTHER(obj)` (also inside an `ACCUM`) sets `env['_reg12']`; a translated `CLONE` sets `env['_reg8']` to the copy's name `"DS<oid>"` (not when the copy is not created: the placed objects of that name would act instead). `env['_regid<k>']` keeps the object id for trigger registrations (`actions.owner_id`). `obj_ref`/`field_obj` read them, and `obj_special(0x20+k).72` used as an object is the object in gname[k]. gname[8] is also written by GETPARTY, nearest-search and combat, so any engine call in an action, ACCUM or SET forgets it (`core.clobber_registers`). Dialog widening keeps the registers (no runtime variable holds them). `SET_OTHER(name(-N))` as a test → `Exists("DSN")` (`core.BOOL_CALLS`). Copies share the original's script name, so a register naming a clone also reaches placed objects of that name. TODOs 7,181 → 6,915: HUNT 140 → 40, SET_ALLEGIANCE 106 → 35, SET_OTHER 346 → 34, GETXY 39 → 20, gname[12] fields 297 → 221 (all in GPL 124: `SET_OTHER(obj_special(0x28).72)` where OTHER comes from the engine at runtime). Scenario `other_register` (Balkazar turns hostile).
- **Text:** DS appends PRINT_STRING pieces with no separator (a strcat); `core.join_text` does the same. `obj_special(0x25).19` (the active member's name) → `<CHARNAME>`.
- **Object fields** (`core.field_formula`, 2026-11-26): `obj_special(0x20+k)` is the object in `gname[k]` (0x25 active member, 0x26 actor, 0x27 target, 0x28 other, 0x2C SET_OTHER). Mapped: 72 id `== name(-N)` → `Name("DSN",obj)`, or a constant in a bafbuild handler, where `env['_owner']` = (owner id, is creature) stands for gname 6/7 (most DS id tests are per-object switches: info points 1341-1346 in GPL 83, actors DS110-114 in GPL 173); 73 status `> 2` (down/dead) → `HPLT(obj,1)`, and false for `Myself`/`LastTalkedToBy` (a dialog's parties are up); 74 allegiance 0/1/2 → `Allegiance(obj,NEUTRAL/GOODCUTOFF/EVILCUTOFF)`; 71.21 sex (1 male, 2 female, as IE) → `Gender(obj,n)`. Creature fields of a non-creature owner stay TODO (DS reads 0 there). Field TODOs 1,213 → 554; the rest are on gname 8/12 ([other register](/tasks/other-object-register.md)), object-vs-object identity (actor == active member), allegiance 4 (the arena side) and fields 86/95/67/20. Fixed by it: the Tari greeting (G1170001) was always "Get away from me, brute!" (scenario `field_conditions`). Talk dialogs are built per handler, not per object, so their id tests stay runtime `Name()` checks.
- **OPAQUE:** values assigned from engine expressions (RANGE, GETPARTY, …) make later conditions on them untranslatable (TODO), never stale runtime checks.
- `core.cnf`: real CNF conversion (distribution, tautologies, subsumption, ≤64 clauses), because merged paths and dialog roots are OR-of-AND formulas.

## Area scripts (`bafbuild.py`)
- `InitBuilder` runs a region's MAS chunk symbolically (same static environment as dlgbuild, GPL `CALL_GLOBAL` inlined). Each dynamic IF/IFCOMPARE splits the path. Paths with the same real actions merge (conditions OR-ed). Each remaining path → one block.
- Guard: `!Global("DS_AREA","GLOBAL",1000+rid)` + `AreaCheckObject("<area>",Player1)`; the block sets DS_AREA, so it runs once per party entry (1042 ↔ mas042; MAS listings use decimal).
- Not run, left as TODO comments in place: dynamic WHILE loops other than the GETPARTY box scan, and untranslatable conditions (their body is skipped). Over 32 paths, the condition is assumed true (43 cases, check these).
- Doors: `Ctx.door(oid)` → `core.DoorRef` (script name `DR<lowest oid>`, cells, toggle, stuck) for doors that are ARE doors ([Area conversion](/conversion/area-conversion.md)). `actions.door_actions`: open = `Unlock` (stuck doors only, they are written locked) + `OpenDoor`; close = `CloseDoor` + `Lock` (stuck). REQUEST 5 (TOGGLE_STATE) on a toggle door (only the arena pen gate 2059) records a pending toggle in `env`; the BLOCK_CELL (close) / UNBLOCK_CELL (open) that follows on a cell within one of the door's cells gives the direction and emits the actions once; the toggle's other cell calls are absorbed. A toggle without such a call does nothing. SET_DOOR (REQUEST 2, a = 0 open / 1 close, forced) → `door_actions` on the ARE door; doors that are also actors resolve too (door-use-semantics). SET_DOOR TODOs 160 → 2 (`NUMTONAME(gnum[59])`). TODOs: TOGGLE_STATE 78 → 74, BLOCK_CELL 14 → 8, UNBLOCK_CELL 52 → 50 Other cells with static coordinates → `OpenDoor`/`CloseDoor` on a hidden cell door (`Ctx.cell_door`); BLOCK_CELL 8 → 0, UNBLOCK_CELL 50 → 1 (computed cell). Sight (REQUEST 12/13): [task](/tasks/block-sight-cells.md).
- CLONE(obj, count, x, y, ..) at the cell of the last `GETXY(o)` → `CreateCreatureObjectOffset("D1C<oid>",o,[0.0])`; at a constant cell → `CreateCreature(..,[px.py],0)`. TRANSFORM (REQUEST 9) → create the new object's CRE at the old one + `DestroySelf()`; `core.order_actions` moves DestroySelf last. Created objects are collected in `ctx.creatures`; the build writes their CREs (71). Not used: `CreateCreatureObject` (id 227 is shared with CreateCreatureObjectEffect in our action.ids; 250 is shared too). "At its start" (TRANSFORM b != 0) is treated as the current place. CLONE makes the copy OTHER (gname[8]), see the register note above.
- Move triggers: `CREATE_MOVE_TILE_TRIGGER(x,y,off,chunk,gate)` / `CREATE_MOVE_BOX_TRIGGER(x,y,w,h,off,chunk,gate)` → ARE proximity region (type 0, `trapped`=1 at 0x6C, flags TRAP_INVISIBLE|TRAP_RESET) with script `<AREA><nn>`, guarded by `Entered([ANYONE])`. GemRB fires Entered once per entry into the polygon; DS fires once per step. Handlers that exits.py already made travel regions are skipped (their side effects are lost: [task](/tasks/travel-region-side-effects.md)). The mode gate byte is ignored.
- In move handlers, gname 5/6/7 → `LastTrigger`. Text pages → `DisplayStringNoName(Myself,@id)`. BAF integer args written `@id` resolve through strings.tra, so strings.tra is written after *all* Stage A translators.
- Split limits: 32 paths per script and 8 nested splits per path. Boxes partly outside the crop keep at least one cell inside. Talk triggers for actors placed in the region are skipped (the ARE dialog field has them).
- TODOs are appended to `todo/todo_rgnXX.txt` as `<AREA>.baf: GPL MAS42@0x...`.

## Object triggers, units, script dialogs
- Registrations and dispatch: [Object triggers](/translation/object-triggers.md). Host: the actor `DS<oid>` (CRE override script at 0x248) when the object is placed or script-created, otherwise the area script. Guards: N → `ActionListEmpty()`; L → `See(Player1)` + `Range(Player1,3·r)` (NOTINLOS: the negation); A → `AttackedBy([ANYONE],0)`; U/K on area objects → info-point `Clicked([ANYONE])`; U/K on creatures → dialog switch ([Creature dialogue](/gameplay/creature-dialogue.md)). W (USEWITH), P (PICKUP), and sight/attack on area hosts are TODO.
- gname in handlers: actor host 5→Player1, 6/7→Myself; area host 5→Player1; move-trigger regions 5/6/7→LastTrigger.
- Resumable units: [Script resumable handlers](/translation/script-resumable-handlers.md) (cut at MAX_DEPTH 5 / 32 paths, backward jumps, STALE conditions; `P<…>` globals; actor resumes need `ActionListEmpty()`).
- **Script-started dialogs:** text or a MENU in a handler ends the block with `ActionOverride(Player1,StartDialogOverride("S<chunk><hash>",Player1))`. DialogBuilder builds that dialog from the text address *with the GPL call stack*, gname mapped for the host (in the dialog, Myself = Player1). The name is a stable crc of the entry key (scenarios use it). N/L blocks that start one also wait for `ObjectActionListEmpty(Player1)`. An open dialog freezes all scripts (DF_FREEZE_SCRIPTS: our DLG flags are 0). Init (MAS) text stays `DisplayStringNoName`.
- Positions: [Party position checks](/translation/party-position-checks.md). USE/LOOK info points: DS's adjacency tests (NEXTTO(gname[5], obj)) stay TODO, so a click works from any distance ([task](/tasks/nextto-adjacency.md)).
- DS1 new-game start: [New game start](/gameplay/new-game-start.md).
- Open semantics: loading a save inside an area does not re-run the init (DS_AREA is saved) ([task](/tasks/save-load-area-init.md)).
