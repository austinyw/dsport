# Dark Sun 1 & 2 → GemRB port: plan and state

**Status (end of session 1, 2026-11-23):**
- Phase 0 (tools) is done.
- Phase 1 (playable areas) is done.
- Phase 3 (GPL → DLG/BCS) is in progress.
- **Next: §6 (plaintext pipeline) and the §5 open bug.** See §7 for the checklist.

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
    translate/{core,actions,dlgbuild,driver}.py     GPL -> DLG translator (+ try_region.py dev helper)
    ie/formats.py                                   TIS MOS WED BMP ARE BAM TLK CRE DLG writers
    gen_ids.py                                      action.ids/trigger.ids from ref/iesdp (BG2 numbering)
    build_game.py                                   current one-shot build (to be split, §6)
    run_capture.ps1                                 launch + window screenshots + posted clicks/keys
  gemrb/override/   hand-written: gemrb.ini terrain.2da startare/mastarea templates dsmarker.2da action.ids trigger.ids
  gemrb/GUIScripts/darksun/  Game.py (autotest hook) GameCheck.py Autodetect.py DSAutoTest.py
  ref/              opends yuan-ti gemrb-src iesdp gemrb-assets (reference clones, read-only)
  extract/          browsing dumps (regions PNG, gpl listings, img, sound, records json)
  build/            GENERATED, never redistribute (build/ds1 game dir, build/translate todo reports, test runs)
```
Commands:
- Records (needed by the build): `.venv/Scripts/python.exe tools/dump_records.py "../Dark Sun" extract/ds1/records`
- Build: `.venv/Scripts/python.exe tools/build_game.py` (about 70 s)
- Play: `gemrb.exe -c dsport\darksun-ds1.cfg`
- Smoke test: `powershell -ExecutionPolicy Bypass -File dsport\tools\run_capture.ps1 -Cfg dsport\darksun-ds1-test.cfg -Out <dir> [-ClickX x -ClickY y -ClickShot n] [-Keys "1:RETURN"]`. Scripted steps are in `Points` in `gemrb/GUIScripts/darksun/DSAutoTest.py` (a point = move party; a string = IE action run by Player1). The build deploys GUIScripts to `<gemrb>/GUIScripts/darksun`.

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
- Static environment + widening (3 variants per location). Budgets: 600 states, 40k runs.
- Variables:
  - gflag n → `GF%03d`, gnum → `GN%03d`, locals → `L<chunk>F<n>`/`L<chunk>N<n>` (all GLOBAL scope).
  - gstr/lstr → tokens `<GSnn>` set by `SetToken`.
  - Object `name(-id)` → `"DS<id>"`. gname 5 → `LastTalkedToBy`, 6/7 → `Myself`.
- DLG names `G<chunk 3d><offset 4X>`. They're assigned through the ARE actor dialog field. TODOs (with the GPL text) go to `build/translate/todo_rgnXX.txt`.
- Current: 125 dialogs, 10,387 states, 1,163 distinct TODOs. 10 are too big, 6 hit recursion, 21 talk handlers have no text (they need BCS).
- Top TODO kinds: UNBLOCK_CELL, MUSIC_LEVEL, TRANSFORM, CLONE at a computed cell, conditions on object fields, GIVE/TAKE items, other REQUEST codes.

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
  - Actions are queued and run *after* the next state's triggers are evaluated. That's why the static environment exists.
- **Path explosion:** asked-once flags create 2^n environments, so widening is mandatory.
- **GemRB practicalities:**
  - Area resrefs are at most 6 chars. `SetTimer` repeats=0 fires once.
  - stdout only flushes on a clean `GemRB.Quit()`.
  - Demo `.ids` files lack most actions/symbols: use our generated ids and numeric arguments.
  - TLK strrefs aren't bounds-checked. The demo UI requests strref 9371; that's harmless.
- **Tooling:**
  - **Never** put `\n`/`\0` escapes in Python code passed through bash heredocs/`sed` (this corrupted files twice). Use Edit/Write or a script file.
  - Files created with the Write tool were lost at 13:08 on 2026-11-23 (they look like a checkpoint rewind) and were rebuilt from the conversation. **Keep dsport under git** (§7).

## 5. Open bug (top priority after §6 step 1)
The prisoner dialog (G00503A3) starts with a correct random opening line but doesn't advance: no Continue button, and posted RETURN/number keys did nothing. Suspects:
1. A text state whose continue transitions are **all conditional**, with none true at runtime. Fix: make the index-0 continue unconditional (alternatives are exhaustive by construction); same for menu fall-backs.
2. The demo UI's continue button (`GUIWORLD.OpenDialogButton(9)` / `OpenContinueMessageWindow`) may not render in this layout. Check by playing the demo's riddler dialog.

Ask the user to play-test by hand (they offered). Click-driven tests via `run_capture.ps1` also work.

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
  1. Translator: emit `.d` + `strings.tra`, write the D→DLG compiler, and require byte-identical (or equivalent) DLGs.
  2. Areas/actors/exits emit yaml/png; compiler builds the binaries.
  3. `build_game.py` becomes Stage B; `install.py` wraps both stages.
  4. Round-trip test.

## 7. Next-session checklist
1. **Put dsport under git** (local only, ignore `build/ work/ extract/ ref/ .venv/`). Ask the user first; they asked to "save work".
2. §6 step 1 (text/dialogs as plaintext + D compiler), then fix §5 and get a full prisoner conversation, with the user play-testing.
3. BCS:
   - MAS init (SetToken for gstr, flag init) → area script.
   - move/look/use/attack/usewith triggers → ARE regions + creature scripts.
   - The 21 no-text talk handlers.
   - Needs the BAF→BCS compiler.
4. Raise or split the dialog size limits (the Announcer, G0040001, is too big).
5. Phase 2 leftovers: doors as IE doors, items → ITM (GIVE/TAKE), monsters → full CRE, sounds/music, DS1 party/chargen.
6. Later: Phase 4 (Dark Sun rules/UI), Phase 5 (DS2), Phase 6 (new art).
