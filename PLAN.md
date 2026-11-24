# Dark Sun 1 & 2 → GemRB port: plan and state

NOTES.md has lists of other games that should be compatible with GemRB or at least used as reference points.

**Status (session 4, 2026-11-23):**
- Phase 0 (tools) is done.
- Phase 1 (playable areas) is done.
- Phase 3 (GPL → DLG/BCS) is in progress. Dialogs now go through plaintext `.d` + `.tra` sources (§6 step 1 done), and the prisoner conversation works in-game (§5 fixed).
- Session 3: fixed the Esc crash (DSEscGuard, see §4 GemRB practicalities); added the play-test harness (`tools/harness.py`, scenarios in `tests/scenarios/`), which replaces reading raw logs.
- dsport is a local git repo (no remote). Commit after each working step.
- Session 4: MAS region init → area scripts (`tools/translate/bafbuild.py` → `work/ds1/src/baf/*.baf` → BCS, set as ARE script). All 32 regions compile; `tests/scenarios/area_init.json` passes.
- Session 4 also: TRANSFORM (REQUEST 9) and CLONE → CreateCreatureObjectOffset/CreateCreature (+ DestroySelf, moved last). The prisoner is freed in-game: 318 → post 2603 + Semyon 319, who talks (`prisoner_free` passes, no log errors).
- Session 4 also: move-tile/box triggers → ARE proximity regions + handler scripts (140 handlers, `move_trigger` passes); full BG2 `object.ids` (the demo one had only Myself/Player1); TLK padded past strref 9371; harness runs in the background by default.
- Session 4 also: object triggers (no-orders, in/not-in sight, attack) → dispatch scripts; handlers are resumable state machines; text/menus in scripts → script-started dialogs. The arena opening plays at game start (`arena_opening`); D1RG02's in-sight encounter works (`move_trigger`). Details in §4 "Area scripts".
- Session 5: harness runs GemRB on a hidden desktop (no window at all). Position checks: GETXY cell tests and the GETPARTY "anyone in this box" loop → `Exists(<obj>[l.t.r.b])` object rectangles (script.2da ADDITIONAL_RECT=1, ea.ids). The DS1 start is now the arena pen (488,152); arena stage 1 waits until the party has left the pen (`arena_opening`).
- Session 5 also: USE/LOOK on objects that are no actors → ARE info points over their sprites, run by a click (`click_look`); harness `click` step.
- Session 5 also: SET_ALLEGIANCE → `ChangeEnemyAlly(who, EA)` (DS bit 1 → ENEMY 255, bit 0 → ALLY 4, else NEUTRAL 128), HUNT → `Attack(Player1)`, GOXY → `MoveToPoint` (cell → px via `ctx.point`) (`hostile_turn`). TODO lines left: HUNT 262, SET_ALLEGIANCE 88, GOXY 54 (computed objects, mostly `('special', 40)` = "other"). Jog by default (RunToPoint in action.ids, "Always Run"). TELEPORT to region 255 (DS storage) → `DestroySelf()` unless the object is teleported back somewhere later (`core.scan_returning`, 17 objects): teleport TODOs 531 → 47.
- Session 5 also (user decision: BG2-style clicks): a creature with USE/LOOK handlers and no talk handler gets the handler as its dialog (talk-handler style, `G<chunk><off>`); its script switches the dialog when T<U|K><oid> changes (`D<oid>` marks which; USE before LOOK). Creatures with a talk handler keep talking (7 TODO). `click_use_creature`.
- **Next: USEWITH (59; BG2-style: use an item on the target), PICKUP (7), sight/attack on area objects; the "other" object (gname[8]/[12], `special 40`) used by the remaining HUNT/SET_ALLEGIANCE/GETXY; FIGHT (combat start at a cell); items (GIVE/TAKE/SEARCH) need ITMs first.**

## 1. Inputs and decisions
- GemRB 0.9.5 win32 binary is in the repo root (source: `ref/gemrb-src` @ b33f0e7).
- DS1 GOG (floppy) is in `Dark Sun/`, DS2 GOG (CD) in `Dark Sun 2/`. They share the same engine family and GFF formats (`docs/FORMATS.md`).
- **Decisions (user, 2026-11-23):**
  - Combat: real-time with pause.
  - Order: DS1 first.
  - Art: upscaled original art (3x) as placeholders.
  - Psionics: faked with innate SPLs and variables.
  - **Scripts: translate GPL → native BCS + DLG.** The user's reason: native files can be hand-extended later.
  - **All generated text and scripts must come from plaintext source files.** End goal: a game owner runs one script → working GemRB files → plays (§6).
- Licensing: never ship SSI data. The demo placeholder UI is CC-BY-SA/OFL. OpenDS and yuan-ti code reused here is MIT (vendored in `tools/vendor`, with its licence).

## 2. Layout
```
dsport/
  PLAN.md  docs/FORMATS.md  docs/GEMRB_REFERENCE.md
  tools/            python (run with .venv/Scripts/python.exe)
    gff.py dsimg.py region.py scmd.py voc.py       readers/decoders
    gpl.py gplir.py vendor/gpl_parser.py           GPL disassembly / structured IR
    dump_records.py dump_assets.py                  extract browsing dumps -> extract/
    rgn2area.py sprites.py actors.py exits.py       region -> ARE/WED/TIS/..., sprites -> BAM, CRE, exits
    translate/{core,actions,dlgbuild,driver}.py     GPL -> .d translator, Stage A (+ try_region.py -> build/tmp_src)
    translate/bafbuild.py                           MAS region init -> <src>/baf/<AREA>.baf (area scripts), Stage A
    plain/dsrc.py                                   .tra read/write, D-subset writer/parser, D -> DLG compiler (Stage B)
    plain/dlint.py plain/dlgdiff.py                 lint .d for stale reads; semantic DLG diff of two builds
    plain/baf.py                                    BAF -> BCS compiler (mirrors GemRB ParseText/ParseBCS), BCS reader, decompiler
                                                    (ie/gsflags.json: merge-strings/direct flags extracted from GemRB source)
    ie/formats.py                                   TIS MOS WED BMP ARE BAM TLK CRE DLG writers
    gen_ids.py                                      action.ids/trigger.ids from ref/iesdp (BG2 numbering)
    build_game.py                                   current one-shot build (to be split, §6)
    run_capture.ps1                                 launch + window screenshots + posted clicks/keys/mouse steps
    harness.py                                      scenario play-test driver -> compact report (tests/scenarios/README.md)
  gemrb/override/   hand-written: gemrb.ini terrain.2da startare/mastarea templates dsmarker.2da action.ids trigger.ids
  gemrb/GUIScripts/darksun/  Game.py (hooks) GameCheck.py Autodetect.py DSAutoTest.py DSDialogUI.py (continue button fix)
                             DSEscGuard.py (Esc crash guard) DSHarness.py (in-game half of tools/harness.py)
  tests/scenarios/  harness scenarios (*.json) + README.md (format)
  ref/              opends yuan-ti gemrb-src iesdp gemrb-assets (reference clones, read-only)
  extract/          browsing dumps (regions PNG, gpl listings, img, sound, records json)
  work/ds1/src/     GENERATED Stage A sources: dlg/*.d, baf/*.baf, text/strings.tra, todo/todo_rgnXX.txt (git-ignored)
  build/            GENERATED, never redistribute (build/ds1 game dir, test runs)
```
`.gitignore`: build/ work/ extract/ ref/ .venv/ __pycache__.
Commands:
- Records (needed by the build): `.venv/Scripts/python.exe tools/dump_records.py "../Dark Sun" extract/ds1/records`
- Build: `.venv/Scripts/python.exe tools/build_game.py` (about 70 s)
- Play: `gemrb.exe -c dsport\darksun-ds1.cfg`
- **Scenario test (preferred):** `.venv/Scripts/python.exe tools/harness.py <scenario>` → PASS/FAIL, dialog transcript with offered options, variable changes per choice, expects, deduplicated log errors, screenshots. Syncs GUIScripts itself. Format: `tests/scenarios/README.md`. Write a scenario for each bug/feature instead of reading raw logs.
- Smoke test (run from the GemRB root; the paths are relative to it; `-Keys` also takes `CLICK@x.y`/`MOVE@x.y`; archives the previous GemRB.log first): `powershell -ExecutionPolicy Bypass -File dsport\tools\run_capture.ps1 -Cfg dsport\darksun-ds1-test.cfg -Out dsport\build\<dir> [-ClickX x -ClickY y -ClickShot n] [-Keys "1:RETURN"]`.
  - Scripted steps are in `Points` in `gemrb/GUIScripts/darksun/DSAutoTest.py`: a point = move the party; a string naming a function in that module = call it (`ProbeDialog` logs the continue window/button, `PressContinue`); any other string = an IE action run by Player1. One step per 3 s tick.
  - The build deploys GUIScripts to `<gemrb>/GUIScripts/darksun`. After editing only GUIScripts, copy them there instead of rebuilding.
- Play-test transcript: after playing, run `.venv/Scripts/python.exe tools/plain/dlgtrace.py` (reads build/ds1/GemRB.log, archives it to build/playlogs/). GemRB overwrites that log on every launch. Traced builds are the default (DS_TRACE=0 disables).
- Feature ideas from the user: FEATURES.md (read at session start).
- Dialog checks: `tools/plain/dlint.py work/ds1/src/dlg [-v]` (stale reads); `tools/plain/dlgdiff.py <dirA> <tlkA> <dirB> <tlkB>` (semantic compare of two builds).

## 3. Phase 0/1 results
- All DS1 and DS2 images decode (0 failures), plus VOC → WAV. DS1 GPL disassembles 250/250 (DS2 258/350, fix in Phase 5). Records → JSON.
- 32 DS1 regions → GemRB areas `D1RG<hex>`:
  - 3x scale, cropped to the used bounds.
  - Walls and scenery baked into the background.
  - Search map from GMAP (terrain.2da: 1 walk, 2 blocked/see-through, 3 walk/opaque, 0 blocked).
- 244 actor types: CRE patched from demo `rabbit.cre`, type-3 BAMs `Dnnnn[G1|G1E]`, anim IDs 0x7000+, script name `DS<oid>`.
- 50 exits from MAS move triggers whose handler does `TELEPORT(32766, region, x, y)`. Travel region + `Exxx_yyy` entrance. Click-verified.
- Verified in GemRB: areas load, walking/pathing/fog work, sprites render, exits work, dialogs start.
- Known gaps:
  - Doors are baked in, so the arena gates block the exits.
  - No wall occlusion polygons.
  - 12 regions have exits behind deeper logic.
  - The party is the demo protagonist.
  - Sprites use the PAL 1 colours for the region-tinted (96-111) and palette-cycling (240-252) ranges.
  - The build is 1.2 GB of uncompressed TIS.

## 4. Phase 3 translator: how it works
- `gplir.py` decodes chunks to Instr objects with expression tuples.
- `dlgbuild.py` symbolically executes a talk handler from its MAS `CREATE_TALKTO_TRIGGER(off, chunk, name(-oid))`:
  - Text runs → NPC states.
  - `MENU` → replies, with entry flags → transition triggers.
  - Dynamic IF/RAND → conditional transitions or ordered root states.
- Static environment + widening (3 variants per location). Widening keeps variables written by the pending (incoming, not yet executed) actions. Root pre-actions are carried into the root state's exits (`carry`). Budgets: 1500 states, 100k runs.
- Variables:
  - gflag n → `GF%03d`, gnum → `GN%03d`, locals → `L<chunk>F<n>`/`L<chunk>N<n>` (all GLOBAL scope).
  - A gstr assigned exactly one constant anywhere (`core.scan_constants`, e.g. MAS 99 sets gstr1 "What do you say?", gstr5 "Goodbye.") is inlined at translation time. Other gstr/lstr → tokens `<GSnn>` set by `SetToken("GSnn",@id)`.
  - **gstr2 = "END", gstr3 = "CLOSE" are text-window control markers**, printed 2,700 times. "END" ends the text state (page break); "CLOSE" is ignored.
  - Object `name(-id)` → `"DS<id>"`. gname 5 → `LastTalkedToBy`, 6/7 → `Myself`.
- Output: `work/ds1/src/dlg/<DLG>.d`. The header comments name the GPL origin and list that dialog's TODOs. Strings go to `text/strings.tra` (@ids in first-use order). `@id` in an action argument becomes a strref at compile time.
- DLG names `G<chunk 3d><offset 4X>`. They're assigned through the ARE actor dialog field. TODOs (with the GPL text) go to `work/ds1/src/todo/todo_rgnXX.txt`.
- Current: 129 dialogs, 20,373 states, 1,345 distinct TODOs. 6 are too big (incl. the Announcer G0040001), 6 hit recursion, 21 talk handlers have no text (they need BCS). The largest DLG is 1.6 MB (G2110001).
- Known stale reads (dlint): 18 in G0260001 (fortune teller; a self-looping state over a computed value) and 1,274 in G2110001 (merchant item menus; the conditions come from inside reply functions). Everything else is clean.
- Top TODO kinds: UNBLOCK_CELL, MUSIC_LEVEL, TRANSFORM, CLONE at a computed cell, conditions on object fields, GIVE/TAKE items, other REQUEST codes.

### Area scripts (session 4)
- `bafbuild.InitBuilder` runs a region's MAS chunk symbolically (same static environment as dlgbuild, GPL `CALL_GLOBAL` inlined). Each dynamic IF/IFCOMPARE splits the path. Paths with the same real actions merge (conditions OR-ed). Each remaining path → one block.
- Guard: `!Global("DS_AREA","GLOBAL",1000+rid)` + `AreaCheckObject("<area>",Player1)`; the block sets DS_AREA. So it runs once per party entry (1042 ↔ mas042; MAS listings use decimal).
- Not run, left as TODO comments in place: dynamic WHILE loops (e.g. GPL 5 GETPARTY loop) and untranslatable conditions (their body is skipped). Over 32 paths, the condition is assumed true (43 cases, check these).
- CLONE(obj, count, x, y, ..) at the cell of the last `GETXY(o)` (gname[1..2]) → `CreateCreatureObjectOffset("D1C<oid>",o,[0.0])`; at a constant cell → `CreateCreature(..,[px.py],0)`. TRANSFORM (REQUEST 9) → create the new object's CRE at the old one + `DestroySelf()`. `core.order_actions` moves DestroySelf last (an actor's queue stops there). Created objects are collected in `ctx.creatures`; the build writes their CREs (71). Not used: `CreateCreatureObject` (id 227 is shared with CreateCreatureObjectEffect in our action.ids; 250 is shared too).
- "At its start" (TRANSFORM b != 0) is treated as the current place. CLONE making the copy "other" (gname[8]) is not modelled.
- Move triggers: `CREATE_MOVE_TILE_TRIGGER(x,y,off,chunk,gate)` / `CREATE_MOVE_BOX_TRIGGER(x,y,w,h,off,chunk,gate)` seen during the init run are collected. Each becomes an ARE proximity region (type 0, `trapped`=1 at 0x6C, flags TRAP_INVISIBLE|TRAP_RESET) with script `<AREA><nn>` = the handler, guarded by `Entered([ANYONE])`. GemRB fires Entered once per entry into the polygon (IF_INTRAP); DS fires once per step. Handlers that exits.py already made travel regions are skipped (their side effects, e.g. text/flags/conditions, are lost: merge later). The mode gate byte is ignored.
- In handlers, gname 5/6/7 → `LastTrigger`. Text pages → `DisplayStringNoName(Myself,@id)` (the message log, no speaker). MENU → TODO and the path ends. BAF integer args written `@id` resolve through strings.tra (`baf.Compiler(strref=)`), so strings.tra is written after *all* Stage A translators.
- Split limits: 32 paths per script and 8 nested splits per path (a loop of IFs otherwise recurses forever).
- Boxes partly outside the crop keep at least one cell inside (they clamped to zero-height slivers).
- Talk triggers for actors placed in the region are skipped (the ARE dialog field has them).
- **Object triggers:** `CREATE_{NOORDERS,INLOS,NOTINLOS,ATTACK,LOOK,USE,USEWITH,PICKUP}_TRIGGER` (in scripts *and* dialogs, `actions.ENTITY`) → `SetGlobal("T<k><oid>",…,handler#)`. k is N, L (in/not-in sight share one slot, as in DS), A, K, U, W or P. GPL file 0 clears the trigger; `CLEAR_LOS` → `TL<oid>`=0. bafbuild generates dispatch blocks per handler (a worklist, because handlers register more):
  - Host: the actor `DS<oid>` when the object is placed or script-created (its CRE override script at 0x248 = `DS<oid>`); otherwise the area script (e.g. the arena gate 2059; Myself = the area).
  - Guards: N → `ActionListEmpty()` (actors); L → `See(Player1)` + `Range(Player1,3·r)` (NOTINLOS: the negation); A → `AttackedBy([ANYONE],0)`. K/U/W/P, and sight/attack on area hosts, are TODO (266).
  - gname in handlers: actor host 5→Player1, 6/7→Myself; area host 5→Player1; move-trigger regions 5/6/7→LastTrigger.
- **Resumable units:** a script runs one block per tick. A handler is translated as far as one block allows (path splitting, static env), then cut with `SetGlobal("P<…>",n)` at: the branch budget (MAX_DEPTH 5, 32 paths), a backward jump (a loop: one iteration per tick), or a condition on a variable incremented in this block (STALE). Unit n runs while P = n; unit 0 runs from the trigger while P = 0. Actor resumes also need `ActionListEmpty()`, so they don't interrupt what the handler ordered.
- **OPAQUE:** values assigned from engine expressions (RANGE, GETPARTY, …) make later conditions on them untranslatable (TODO), never stale runtime checks (dlgbuild too).
- **Script-started dialogs:** text or a MENU in a handler ends the block with `ActionOverride(Player1,StartDialogOverride("S<chunk><hash>",Player1))`. DialogBuilder builds that dialog from the text address *with the GPL call stack* (`build(chunk, addr, stack)`), with gname mapped for the host (in the dialog, Myself = Player1). The name is a stable crc of the entry key (scenarios use it). N/L blocks that start one also wait for `ObjectActionListEmpty(Player1)`. An open dialog freezes all scripts (DF_FREEZE_SCRIPTS: our DLG flags are 0). Init (MAS) text stays `DisplayStringNoName`.
- **Text:** DS appends PRINT_STRING pieces with no separator (a strcat); `core.join_text` does the same (before session 4 they were joined with newlines). `obj_special(0x25).19` (the active member's name) → `<CHARNAME>`.
- `core.cnf`: real CNF conversion (distribution, tautologies, subsumption, ≤64 clauses), because merged paths and dialog roots are OR-of-AND formulas.
- Harness: `{"dialog": "<name>"}` waits for a script-started dialog; `start.pre_globals` are set before any game script runs (`DS_AREA: 1042` skips the start area's init and with it the arena opening). Scenarios meet real encounters now (e.g. object 248 in D1RG02): answer them in the scenario.
- **USE/LOOK on objects that are no actors (session 5):** each placement of the object in its region gets an ARE info point (type 1) over its OJFF sprite box (`bafbuild.object_boxes`; no sprite: a 32 px box). Its script `<AREA><nn>` holds the handler units, unit 0 guarded by `Clicked([ANYONE])` (GameControl adds trigger_clicked and runs the script at once; info-point scripts also run every tick, so resume units work). DS had separate look/use commands, GemRB one click: USE if a USE handler is set, else LOOK (LOOK blocks add `Global("TU<oid>",0)`). Not modelled yet: DS's adjacency tests (NEXTTO(gname[5], obj)) stay TODO, so a click works from any distance.
- **Positions (session 5):** after `GETXY(obj)` of a known object, `gname[1]`/`gname[2]` compared with a constant → `Exists(<obj>[l.t.r.b])` (`core._pos_cmp`, `core.in_boxes`; cell c → area px `(c*16 - crop) * 3`, clamped to the crop). The idiom `it=GETPARTY(it); IF it!=9999: GETXY(gname[8]); IF <x/y tests>: flag=v ELSE done=1` is matched whole (`InitBuilder.party_scan`) → one `Exists([PC][rect])` per conjunction (same member must satisfy it), path split on the OR. Scripts only (`env['_geom']`); dialogs can't (the DLG text parser has no rects). GemRB filters rects after object matching (`Targets::FilterObjectRect`), so named objects and `Myself` work; for actor senders `[PC]` matching still needs LOS from the sender.
- TODOs are appended to `todo/todo_rgnXX.txt` as `<AREA>.baf: GPL MAS42@0x...`.
- DS1 new-game start (yuan-ti dsun-exe-reference): region 42 at original px (488,152), in the arena pen (`build_game.START_PX`).
- Open semantics: loading a save inside an area does not re-run the init (DS_AREA is saved). Check what DS did.

### Lessons learned (keep these)
- **GPL control flow:**
  - `IF T` jumps to T when accum is 0. **T is often the ELSE opcode itself; landing there means "enter the else body"** (`Else` jumps only when the IF branch ran). Handled by `false_target()`.
  - `ORELSE T` skips the remaining cases if one matched.
- **Randomness:**
  - `RAND n` = 0..n inclusive → `RandomNum(n+1,k+1)`. The last value of an exhaustive switch is unconditional.
  - IE `RandomNum` **re-rolls per evaluation**, so express a switch by ordering (cases carry `RandomNum`, the default has none). Never AND-chain negated RandomNums.
  - A player reply can't branch randomly: collapse it to one case and record a TODO.
- **DLG evaluation order (GemRB):**
  - Roots: first true in trigger order. Every condition combination needs a root. OR-merge conditions per target; clone states that need pre-actions (never mutate shared ones).
  - Text-less continues: **highest-index true wins**, so the unconditional one goes at index 0.
  - Actions are queued and run *after* the next state's triggers are evaluated. That covers reply triggers and continue triggers alike (both are evaluated when the state is displayed). That's why the static environment exists, and why widening must keep pending writes.
- **Path explosion:** asked-once flags create 2^n environments, so widening is mandatory.
- **GemRB area-script execution (session 4, from GameScript.cpp/Map.cpp/Game.cpp):**
  - Blocks are evaluated in order. With `Continue()`, a later block's condition is evaluated after the earlier block has *queued* its actions, but before they run (SetGlobal is queued, not immediate). So all blocks in one pass see the values from before that pass.
  - Maps are `IF_NOINT`: while an action is queued on the area, no new block starts.
  - `OnCreation` fires once per Scriptable construction. `MAX_MAPS_LOADED` is 1, but master areas (mastarea.2da) stay loaded and keep running their scripts without PCs. So OnCreation is no "party entered" signal: use the DS_AREA guard.
- **GemRB practicalities:**
  - Area resrefs are at most 6 chars. `SetTimer` repeats=0 fires once.
  - stdout only flushes on a clean `GemRB.Quit()`.
  - Demo `.ids` files lack most actions/symbols: use our generated ids (`tools/gen_ids.py gemrb/override`: action, trigger and object.ids from IESDP BG2). The demo object.ids had only Myself/Player1, so `LastTalkedToBy`/`LastTrigger` etc. did not resolve before session 4.
  - TLK strrefs aren't bounds-checked. The demo UI requests strref 9371: past the end, GemRB reads string text as an entry header ("Invalid seek position" errors). The build pads the TLK to 9400 entries.
  - The core calls `GUIWORLD.OpenContinueMessageWindow`/`OpenEndMessageWindow` by name, so they can be wrapped from our scripts (DSDialogUI).
  - **Esc crash (session 3):** Esc that no view consumes makes `Window::OnKeyPress` close (hide) the focused window. If that is GAMEWIN, the screen goes black and the next mouse event, which `NextEventWindow` still sends to gameWin, hits `assert(target->IsVisible())` in Window.cpp:565 → abort. Found from the crash dumps (`%LOCALAPPDATA%\CrashDumps`; the assert text is in the dump as UTF-16). Fix: DSEscGuard, a global Esc button hotkey hosted in GAMEWIN. It is installed by timer *after* EnterGame, because a window focuses the first focusable subview added to it, and EnterGame runs before GameControl is added. Esc should later pause and open a menu (FEATURES).
  - Dialog transition actions are queued on the speaker and run when the **next** choice is made (or the dialog ends). The harness matches them through the DT trace variable.
  - `GemRB.MoveToArea` keeps the party's old coordinates; arriving off the new map, a later `JumpToPoint` does nothing. The harness travels with `LeaveAreaLUA(area,"",[x.y],0)` per PC. (The old way made `move_trigger` pass by accident: the party appeared briefly near a 248.) Object 248 is placed 8 times in D1RG02, plus 4 clones: `"DS248"` is ambiguous.
  - Harness `start.pos` always travels with `LeaveAreaLUA` (also within the start area): `JumpToPoint` from the DS1 start in the pen is lost, so D1RG2A scenarios had silently stayed in the pen.
  - GemRB hit-tests creatures by their selection circle at the feet (`Selectable::IsOver`), not the sprite; a placed creature may stand elsewhere than its ARE point (moved off blocked cells), so the harness clicks creatures by name (`{"click": "DS318"}` → `MoveViewObject`). A click-talk needs the button held across frames (posted down/up back to back did nothing). `Dialogue(obj)` uses the *speaker's* dialog (BD_SOURCE): not a test for party-initiated talk.
  - GemRB merges `unhardcoded/shared/gemact.ids` (ids 392-399, e.g. 395 StartDialogOverride) into action.ids: our extra actions use 400+.
  - Posted clicks on the hidden desktop: SDL answers WM_MOUSELEAVE by moving its mouse to the real cursor (screen 0,0 there), which made GemRB edge-scroll and click the wrong spot. `harness.center_on_cursor` moves the window so its client centre is at screen (0,0); `post_click` waits one frame after the first move (GameControl picks the object under the mouse once per frame).
  - Posted WM_KEYDOWN needs the scancode in lParam bits 16-23, or SDL drops it (run_capture now does this).
- **Tooling:**
  - **Never** put `\n`/`\0` escapes in Python code passed through bash heredocs/`sed`. This corrupted files 4 times (twice more in session 2, once more in session 3). Make code edits with Edit/Write only.
  - Don't run smoke tests before archiving the user's GemRB.log: GemRB overwrites it (run_capture and harness now archive it to build/playlogs/ first).
  - Files created with the Write tool were lost at 13:08 on 2026-11-23 (they look like a checkpoint rewind). dsport is now under git: commit often.

## 5. Resolved: the prisoner dialog didn't advance (session 2)
- Cause: `GUIWORLD.OpenDialogButton` positioned the continue window from the message window's pre-dialog frame, which put it at y=768, off screen at 1024x768. The dialog itself was fine.
- Fix: `DSDialogUI.py` re-anchors the window to the message window's bottom strip each time a continue/end button opens. It is installed from `Game.EnterGame`.
- Follow-up bug: the menu showed only "Goodbye.", caused by stale reads after widening (fixed in the translator, see §4).
- Cosmetic: the continue/end button shows no label, although TLK 66/67 = "Continue"/"End dialog". Probably font/colour in the placeholder UI.

## 6. Target architecture: user-run installer with plaintext sources (user requirement)
**Today `build_game.py` decodes the GFFs and writes binary DLG/TLK/ARE straight away; dialog text never exists as an editable file.** The TLK "seek" errors were GemRB reading *our generated* dialog.tlk, not GFF reads. Required split:
```
Stage A  extract (needs the user's game files; deterministic, re-runnable)
  GFF ─► work/<game>/src/
           text/strings.tra       @id = ~text~         (WeiDU .tra style)
           dlg/*.d                dialogs, WeiDU D syntax using @ids
           baf/*.baf              area/region/creature scripts (BAF source)
           areas/<area>.yaml      crop, entrances, actors(+dialog), exits, trigger regions
           art/... png, snd/... wav, palettes json, records json
           todo/*.txt             untranslated GPL with the original disassembly
Stage B  compile (no game files needed; only src/ + port content)
  src/ + dsport/gemrb/ (UI, 2DAs, ids) + dsport/patches/<game>/ (hand edits that override src by name)
       ─► game dir (chitin.key, override/, dialog.tlk) + cfg
install.py --game ds1 --source "<GOG dir>" --gemrb "<GemRB dir>"  = verify install → A → B → deploy GUIScripts → cfg
```
- **Compilers (Python, no WeiDU dependency; the output stays WeiDU/NearInfinity compatible):**
  - .tra → TLK
  - D subset → DLG
  - BAF → BCS (encode per GemRB GameScript and our ids)
  - area yaml + png → ARE/WED/TIS/SR/HT/LM/MOS
  - png → BAM
- **Hand edits** live in `patches/` and survive re-extraction.
- **Validation:** OpenDS `verify-install` + source hashes.
- **Distribution:** dsport (code only), e.g. as a zip or a GitHub repo with a bundled-Python exe later.
- **Refactor order:**
  1. ✅ (session 2) Translator emits `.d` + `strings.tra`; `plain/dsrc.compile_dir` compiles them. Verified semantically identical to the old direct output (125/125). Actor names still go straight into the TLK (move them to .tra in step 2).
  2. Areas/actors/exits emit yaml/png; compiler builds the binaries.
  3. `build_game.py` becomes Stage B; `install.py` wraps both stages.
  4. Round-trip test.

## 7. Next-session checklist
1. ✅ dsport under git (session 2).
2. ✅ §6 step 1 and §5. The user played the prisoner conversation (session 3): it works. Esc crash fixed. `tests/scenarios/prisoner_free.json` passes.
   - ✅ (session 4) Objects 319/280 are created by the translated CLONE; the SetDialog error is gone.
   - Check: freed Semyon (319, talk handler @0x1982 → @0x564) still offers "Should I untie you?/I'll free you!". This follows the translated GPL flags (lflag 27/7); verify against DS1 play.
   - The harness resolves dialogs statically: pass `"dlg"` for actors whose dialog is set at runtime.
   - Open: reply text `<CHARNAME>` shows literally (DS used the player's name as a reply; set the CHARNAME token or map it).
2b. ✅ Harness (FEATURES items 1+2, session 3): scenario JSON → in-game run → report. Still missing: custom party creation (needs chargen), journal/quest checks, combat outcomes, scenario starting from a save.
3. **BCS (next):**
   - ✅ BAF→BCS compiler (session 3): `tools/plain/baf.py compile|decompile|check`. Verified in-game by `tests/scenarios/baf_roundtrip.json` (merged global strings, LOCALS, negation, OR(n), ActionOverride, objects by name and nested, Continue). Format notes are in the module docstring.
   - ✅ (session 4) Translator emits `.baf` per region (MAS init → area script) into work/ds1/src/baf/; the build compiles them (`baf.compile_dir`) and sets the ARE script. Steps 1–3 below are done; continue at step 4.
   - **Start here (handoff written at the end of session 3):**
     1. Read §4 (translator internals and lessons) and `tools/plain/baf.py` (docstring = format rules). Run `tools/harness.py prisoner_free` and `baf_roundtrip`: both must PASS before you change anything.
     2. Stage B first: in `build_game.py`, compile `work/ds1/src/baf/*.baf` → `build/ds1/override/<RES>.BCS` with `baf.Compiler()` + `baf.write_bcs()` (the way `dsrc.compile_dir` does dialogs). Hook-ups that already exist: `ie/formats.py` Area `.script` → ARE 0x94 (area script) and region dict `'script'` → region 0x7C. CRE `script_override` is at 0x248.
     3. Stage A: write a `.baf` emitter in `tools/translate/` and reuse dlgbuild's GPL→IE condition/action mapping (`actions.py`, `core.py`). The first target is the MAS init of region 0x2A (arena, where the prisoner is) → area script `D1RG2A`. Guard one-shot init with a `Global("<area>_INIT","GLOBAL",0)` block. Check what GemRB runs on area load (`OnCreation()` trigger, area script each tick) and record it in §4.
     4. ✅ (session 4) The prisoner TRANSFORM/CLONE (todo_rgn2A.txt): CreateCreature with a point + script name, so `ActionOverride("DS319"/"DS280",...)` finds the actors. Add a harness scenario that frees the prisoner and expects the new actor (`expect: See("DS319")` or similar).
     5. Write a scenario for each translated behaviour. Never debug from raw logs when a scenario can show it.
   - Gotchas found in session 3: dialog transition actions run when the *next* choice is made. Our object.ids is the demo one (no ea/general/... ids, so `[PC]`-style specifiers need numbers or new ids files). `action.ids` has a malformed `BashDoor('0':Object*)` line (baf.py skips it; gen_ids.py should be fixed).
   - MAS init → area script (mostly gnum resets and trigger registration; gstr init is no longer needed, see §4). Region-enter semantics: run on every area load (check GemRB's `OnCreation` for areas).
   - move/look/use/attack/usewith triggers → ARE regions + creature scripts.
   - The 21 no-text talk handlers.
4. Dialog size: 6 still too big (Announcer G0040001, G0720001, G0290001, G2010001, G1680001, G1900001) and 6 hit recursion. Splitting via EXTERN is an option. Fix the stale reads in G2110001/G0260001.
5. Phase 2 leftovers: doors as IE doors, items → ITM (GIVE/TAKE), monsters → full CRE, sounds/music, DS1 party/chargen.
6. Later: Phase 4 (Dark Sun rules/UI), Phase 5 (DS2), Phase 6 (new art).
