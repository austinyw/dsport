---
type: reference
title: "GemRB reference"
description: "Doc/source/IESDP links and the GemRB 0.9.5 engine facts the darksun GameType depends on."
status: draft
tags: [gemrb, iesdp, links, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: gemrb-reference-md
    resource: git:77ea09f:docs/GEMRB_REFERENCE.md
    title: "docs/GEMRB_REFERENCE.md (removed; content moved here)"
---

# GemRB reference

Our binary is **GemRB 0.9.5 (commit b33f0e7)**; its read-only source is the worktree `D:\Downloads\gemrb\gemrb-wt\ship` (branch `ship` of the clone). The local GUIScripts, `doc/en/gemrb_ini.txt` and that worktree are authoritative for our shipped binary. The one GemRB git clone is `D:\Downloads\gemrb\gemrb` (origin = the user's fork, upstream = gemrb/gemrb): use it to inspect current upstream code (`upstream/master`) and to stage upstream MRs, each in its own worktree `D:\Downloads\gemrb\gemrb-wt\pr-<slug>` branched from `upstream/master` (never modify the shipped binary or the `ship` worktree). Builds go to `D:\Downloads\gemrb\gemrb-build` ([workspace layout](/reference/repository-layout.md#workspace-outside-the-repo-since-2026-12-01)). The web docs track master. Operational lessons: [GemRB practicalities](/engine/gemrb-practicalities.md). Upstream PR standards: [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

**GemRB knowledge bundle (user, 2026-12-02):** `D:\Downloads\gemrb\gemrb\.okf\` is an OKF bundle about GemRB itself (architecture, plugins, resource search path, GameScript, effects, GUIScript, file formats, unhardcoded tables, gemrb.ini flags, game types, build/test runbooks), written by `/okf:okf` on the clone's `master`. Read it as a map before digging into GemRB source (start at its `index.md` / `getting-started.md`); it describes upstream master, so check 0.9.5 facts against the `ship` worktree. It is **local only**: `/.okf/` is in the clone's `.git/info/exclude` (shared by every `pr-` worktree, itself never committed), so it never goes into an upstream commit or push. Never `git add -f` it, never copy it into a `pr-` worktree, and never move the exclude into GemRB's `.gitignore` (that would be an upstream change). It exists only in the main clone, not in the `pr-` worktrees: read it by its absolute path.

## Local docs (`D:/Downloads/gemrb/doc/en`, matches our binary)
Read these before the web docs, which track master. Check here for an engine feature before building one.
- `Engine/`: Charcolors, Containers, Doors, Effects, Projectile, Triggers, Usability (engine behaviour notes).
- `Tables/`: one file per engine 2DA (format and meaning): HPBARB ability aligns areapro avatars avprefix cgtable classes clowncol comment containr damage defsound dmginfo fistweap fonts formatio guibtact item_use itemsnd itemspec itemtype itemuse magesch modal overlay pathfind pdolls pictures polystat proftype qslots races randitem restmov savegame script shtable skills skillsta slottype spells splprot splspec stances start states storespl strings table_template textscrn wildmag.
- `gemrb_ini.txt` (gem-*.ini GameType flags), `default_ini.txt`, `EngineChanges.txt` (where GemRB differs from the originals), `CheatKeys.txt`.
- The per-game tables these describe are in `unhardcoded/<game>/` (e.g. `skills.2da` for bg2, `skillsta.2da` for iwd2).

## Core docs
- Docs index: https://gemrb.org/Documentation.html
- Engine overview: https://gemrb.org/Engine-overview.html
- Dev docs (startup sequence, building, debugging): https://gemrb.org/Dev-docs.html
- GUIScript intro: https://gemrb.org/GUIScript/Index.html
- Function list: https://gemrb.org/GUIScript/Functions.html. Each function has a page at `https://gemrb.org/GUIScript/functions/<Name>.html`.
- GUI structure: https://gemrb.org/GUIScript/GUI-structure.html
- Settings/manpage: https://gemrb.org/Manpage.html
- Cheats and the Python console: https://gemrb.org/Cheats.html
- Modding: https://gemrb.org/Modding.html
- Text encodings: https://gemrb.org/Text-encodings.html
- Build: https://gemrb.org/MSVC-build.html, https://gemrb.org/MSYS2-build.html, https://github.com/gemrb/gemrb/blob/master/INSTALL

## Source / tools
- GemRB: https://github.com/gemrb/gemrb. The GUIScript plugin is `gemrb/plugins/GUIScript`, the GameScript core is `gemrb/core/GameScript/`.
- GUIClasses.py: https://github.com/gemrb/gemrb/blob/master/gemrb/GUIScripts/GUIClasses.py
- gemrb-assets (demo source data): https://github.com/gemrb/gemrb-assets (cloned to `ref/gemrb-assets`)
- iesh (by the GemRB team; user pointer 2026-11-26): https://github.com/gemrb/iesh, an Infinity Engine resource tool (read its README before first use; candidate for inspecting our built CRE/ITM/ARE/DLG files instead of reading raw bytes).
- NearInfinity: https://github.com/NearInfinityBrowser/NearInfinity
- Forum: https://www.gibberlings3.net/forums/forum/91-gemrb/

## Our upstream issues and PRs
Opened by the user from `pr-<slug>` branches pushed to austinyw/gemrb ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).
- Buffered BCS read (`CacheScript` maps loose scripts; branch `pr-bcs-upstream-patch`, commit `41d4b966d`; [bcs-upstream-patch](/tasks/bcs-upstream-patch.md), SonarCloud rework in [bcs-upstream-sonar](/tasks/bcs-upstream-sonar.md)): issue https://github.com/gemrb/gemrb/issues/2587, PR https://github.com/gemrb/gemrb/pull/2588 (opened 2026-12-02).
- Music in its real channel count (ACMReader plain ACM = stereo, SDLAudio stream format, MusicLoop channels; branch `pr-music-channels`, commits `5d469c864`, `a3c17a3bb`, `9233ad370`; [upstream-music-channels](/tasks/upstream-music-channels.md)): issue https://github.com/gemrb/gemrb/issues/2590, PR https://github.com/gemrb/gemrb/pull/2589 (opened 2026-12-02).
- OpenAL outdoor reverb error (SetReverbProperties checks errors, MapReverb accepts only the EFX decay range; branch `pr-openal-sticky-reverb-error`, commits `9f75fdc64`, `0987b8b10`; [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md)): issue https://github.com/gemrb/gemrb/issues/2591, PR https://github.com/gemrb/gemrb/pull/2592 (opened 2026-12-02).
- config.h written after the dependency and platform checks (first configure missed `HAVE_OPENAL_EFX_H` and `BAKE_ICON`; branch `pr-efx-configure-order`, commit `2e08c98df`; [upstream-efx-configure-order](/tasks/upstream-efx-configure-order.md)): issue https://github.com/gemrb/gemrb/issues/2593, PR https://github.com/gemrb/gemrb/pull/2594 (opened 2026-12-02).
- Pointer kept in place on fullscreen switches (`SDL20VideoDriver`; branch `pr-upstream-fullscreen-cursor`, commit `e38ace9d6`; [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md)): issue https://github.com/gemrb/gemrb/issues/2595, PR https://github.com/gemrb/gemrb/pull/2596 (opened 2026-12-02).
- Window size kept when leaving fullscreen (`SDL20VideoDriver`; branch `pr-upstream-fullscreen-window-size`, commit `7618334c1`; [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)): issue https://github.com/gemrb/gemrb/issues/2597, PR https://github.com/gemrb/gemrb/pull/2598 (opened 2026-12-02). Shares `SetFullscreenMode` with #2596: whichever is merged second needs a rebase (`SDL20Video.h` conflict).

## IESDP (target formats)
The source is cloned to `ref/iesdp` (action yml in `_data/actions`, triggers in `scripting/triggers/bg2triggers.htm`, file-format field tables in `_data/file_formats/<fmt>/*.yml`).
- Main page (entry point for all Infinity Engine formats, scripting, IDS, opcodes; user pointer 2026-11-26): https://gibberlings3.github.io/iesdp/main.htm
- File formats: https://gibberlings3.github.io/iesdp/file_formats/index.htm
- CHU: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/chu_v1.htm
- BCS: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/bcs.htm
- ITM v1: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/itm_v1.htm (header 0x72, ability 0x38, effect 0x30 bytes)
- Actions: https://gibberlings3.github.io/iesdp/scripting/actions/index.htm
- Triggers: https://gibberlings3.github.io/iesdp/scripting/triggers/index.htm
- Objects: https://gibberlings3.github.io/iesdp/files/ids/bgee/object.htm
- Variables: https://gibberlings3.github.io/iesdp/appendices/variables.htm
- Scripting tutorial: https://www.pocketplane.net/tutorials/simscript.html

## Running on GemRB master (2026-12-02)
Master (checked at 1900789bd) split class names and IDs out of `classes.2da` into `clastext.2da` (badf5175b, 2026-03-31; columns `CLASSID KITID LOWER DESCSTR MIXED`, same rows as `classes.2da`). `InitActorTables` loads it optionally but dereferences it unchecked, so a game without it crashes (0xC0000005 in `TableMgr::QueryFieldUnsigned` right after `[Actor]: Examining classes.2da`, from `SetupGame`'s `CreatePlayer`; no dump on the hidden desktop, run `gemrb.exe` under `cdbX64 -g -c "kn 25; q"` instead). Item usability (f87a91874, `ResolveTableValue`) then finds `itemuse.2da`'s CLASS `MCOL` in `clastext` and reads `VCOL` from `classes`, and races do the same with `racetext`/`racedata` (only when `itemuse.2da` names `racetext`; ours names `races`, which keeps the old lookup). `tools/rules.py` writes a `CLASTEXT.2DA` whose `CLASSID` sits at column 5 like `classes.2da`'s `ID`, so one `itemuse.2da` works on 0.9.5 (which ignores `clastext`) and on master. Master's demo ships an empty `demo\override\clastext.2da`, which Stage B copies first and our table overwrites: a build whose Stage A predates the table keeps the empty one, which does not crash but registers no class (every `CLASSID` reads 0). The master GUIScripts read `clastext`'s `LOWER`/`MIXED`/`DESCSTR`. With it the game reaches the first dialog on master. **Saving** then hit `Assertion failed: stream->GetPos() == CREOffset + EffectsOffset` (`CREImporter.cpp:2774`, exit 0xC0000409) in every scenario that saves: master's `PutInventory` maps CRE slot word `i` to the `slottype.2da` row whose `SAVEORDER` is `i` (0.9.5 used row `i + 1`), and a table without the column writes no items while the header offsets count them. Our `gemrb/override/slottype.2da` has `SAVEORDER` = row − 1 (fist −1), the 0.9.5 order; 0.9.5 does not read the column. Afterwards 86 scenarios pass on master; the rest are filed (GUIScripts API drift, a save/load crash, dialogs that do not start) ([ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md)). **`GemRB.SaveGame` needs a preview on master** ([master-save-load-crash](/tasks/master-save-load-crash.md), 2026-12-03): master's `GemRB_SaveGame` takes an area preview sprite as its 4th argument (`SaveGame(save, name, version, preview)` / `SaveGame(slot, version, preview)`; the shared `GUISAVE.py` passes `GemRB.GetGamePreview()`). Left out, `preview` stays `nullptr` and `SpriteFromPy(nullptr)` crashes (0xC0000005, no Python error; the run.log ends at `[LoadScreen] close`, the last line before the save step). An explicit `None` would reach `PutImage` with an empty sprite. 0.9.5 makes the preview itself and rejects a 4th argument with `TypeError` before saving. Our only direct callers are harness steps: `DSHarness.SaveAs(name)` tries the master form and falls back. Upstream fix: [upstream-savegame-preview-null](/tasks/upstream-savegame-preview-null.md). The `Couldn't find` lines for `months.2da`, `restmov.2da`, `npclevel.2da`, `damage.2da`, `overlay.2da`, `qslots.2da` are optional tables. A scratch override can be tried without rebuilding: `GemRBOverridePath=<dir>` in the cfg, with a copy of the install's `override\*` plus `override\darksun\<table>` (without the copy master stops on `Cannot load statistic name mappings`).

**Common-GUIScripts drift on master** ([master-guiscripts-api-drift](/tasks/master-guiscripts-api-drift.md), 2026-12-03; `build_game.deploy_guiscripts()` runs the install's common modules under our `darksun/` scripts, so each change must work with both versions):
- `GUICommon.IsDualClassed(actor, verbose)` (0.9.5, tuple of class row indices) became `IsDualClassed(actor)` -> bool, which calls `IsDualClassedDetailed(actor, verbose=True)` (6-tuple of class row names) through the module global. `DSCharGenRules.PatchGUICommon()` patches `IsDualClassedDetailed` when it exists, else `IsDualClassed`.
- `GUICommon.SetEncumbranceLabels` moved to `InventoryCommon`; our `GUIINV.py` takes whichever exists.
- Master's `CommonTables` loads `racetext.2da` as `Races` and `racedata.2da` as `RaceData` (`SAVE`, `CANDUAL`, `USABILITY`; `HASINFRA` for the engine), and `LUCommon.SetupHP` reads each class's HP table from `hpclass.2da` (`TABLE`) instead of `classes.2da`'s `HP`. The stock bg2/shared copies lack the DS rows: a dwarf lost its racial saves and `FinalizePC` stopped on `Can't find resource`. `tools/rules.py` writes `RACETEXT.2DA` (all `races.2da` columns plus `NAME`/`DESCSTR`/`UPPERCASE`), `RACEDATA.2DA` (`HASINFRA` 0; no racial save is `SAVE -1`, since a `*` cell reads as the table default `0` and `SetupSavingThrows` then loads a table named `0`) and `HPCLASS.2DA`; 0.9.5 reads none of them.

## Engine facts we depend on (verified in 0.9.5 source)
- **Custom GameType** works with no C++ changes ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). GemRB looks in `GUIScripts/<type>`, `override/<type>`, `unhardcoded/<type>`, and needs a game dir with `chitin.key` (an empty KEY is fine). A per-type `GameCheck.py` overrides the shared one.
- **Startup:** `Start.py` → `LoadGame(None)` → `SetupGame.CreatePlayer` → `EnterGame` → `Game.py`. The base GAM name = INIConfig basename. If the GAM area is empty, the `startare.2da` row `START_AREA` is used.
- **Area aux maps** are `<6 chars of WED>SR/HT/LM`, at size (w/16)×(h/12). The search-map meaning is set by `terrain.2da`.
- **ARE:** the song and rest headers are always read. Actor schedule is at 0x40, dialog at 0x48, CRE at 0x80. Info points are 0xC4 bytes. Travel regions fire only after a player click (`lastExit`/`IF_USEEXIT`).
- **Rest:** `Game::RestParty` always rests 8 hours of `Time.hour_size` (300 s × 15 ticks, both hardcoded), then raises `PartyRested` on the PCs, the Game (global script `BALDUR`) and the area. With a dream (`dream >= 0`: the `RestParty()` action passes 0, the shipped rest button 2) it reads `GetResourceStream("drmtxt2")->Size()` with no null check: without a `drmtxt2.2da` every such rest crashes (access violation, also on GemRB master 2026-11-28). The port ships an empty `override/drmtxt2.2da` (size 0 = no text dreams). `restmov.2da` is optional (missing = no rest movies). Upstream fix: [task](/tasks/drmtxt2-upstream-mr.md).
- **BCS loading is byte-wise:** `GameScript::CacheScript` parses the script straight from a `FileStream`, and `DataStream::ReadLine` calls `Read()` once per byte, so a big script is slow on first area entry (D1RG2A.BCS, 2.77 MB: 2077 ms, 86 ms when read into a `MemoryStream` first; [Profiling with Tracy](/reference/tracy-profiling.md)). User decision 2026-12-01: the fix is offered upstream ([task](/tasks/bcs-upstream-patch.md)), not shipped in a build of our own; the stock binary stays slow until a release has it.
- **WED:** wall groups = ceil(w/10)×ceil(2h/15) entries, required even when empty.
- **CRE:** the script name = death variable at 0x280. Override script at 0x248. Inventory: GemRB reads `rows(slottype.2da) - 1` slot words (+ equipped slot + header) from the CRE, so the slot count follows our table; CRE word i = row i+1 of slottype.2da, whose row name is the slot number.
- **Items:** `itemtype.2da` row = ITM item type, column j = slot-type bit j (max 32 columns); `slottype.2da` rows define slots (type bits, CHU control id, effect: 1 item, 2 fist, 4 melee, 5 missile, 6 left hand, 7 head). Every effect-1 row calls SetArmorSlot, so the last one wins. The demo inventory (`GUIScripts/demo/GUIINV.py`) skips slot types without a button.
- **avatars.2da TYPE 3** = two BAMs `PFX G1`/`G1E`, 48 cycles = 6 groups × 8 directions.
- **DLG:** root states have state triggers and run in trigger order, first true wins. Text-less transitions are evaluated **descending**, highest true wins. Actions are queued (BreakInstants) and run after the next state is shown ([Dialog evaluation order](/engine/dialog-evaluation-order.md)).
- **IE `RandomNum()`** re-rolls on each evaluation.
- **Python API:** `ExecuteString(action, slot)` runs an IE action. `GameControlSetScreenFlags(SF_CENTERONACTOR)` centres the camera. `GetAreaInfo()` PositionX/Y = **mouse**, not the view. `SetTimer(cb, ms, repeats)`, where repeats=0 fires once. `Window.CreateButton(id, x, y, w, h)` adds a control at runtime.
- **No generic "call Python" action exists.** `FixEngineRoom()` → `Maze.CustomizeArea` is the only stock bridge.
- **Fullscreen:** Ctrl+F (a WindowManager hotkey, also flips the `Full Screen` var) and `GemRB.SetFullScreen(0|1)` call `SetFullscreenMode`; `-1` does not toggle (it is cast to bool = on). SDL2 uses `SDL_WINDOW_FULLSCREEN_DESKTOP`: no mode change, the Width x Height logical screen is scaled to the desktop height and pillarboxed. `Fullscreen=1` in the cfg starts that way (scenario `fullscreen_toggle`, 2026-11-28). On the user's PC every switch back to windowed makes the window 16x14 px smaller and moves it 8x4 px: WindowBlinds is loaded into `gemrb.exe` and draws a 12/36/12/14 px frame where Windows reports 4/32/4/4, and SDL 2.0.22 restores the window by the reported frame. Not expected on a PC without a window skinner (unchecked). Measure with `tools/gemrb_fullscreen_probe.py`; fix and open choice: [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md) (2026-12-01).
- **GUI scaling (source read, 2026-11-28, ui-scaling-research):** stock GemRB has no GUI-only scale. The only scale is SDL2's: `SDL_RenderSetLogicalSize(Width, Height)` stretches the whole logical screen (area, CHU windows, fonts, cursor alike) to the window or desktop, keeping the aspect ratio (letterbox/pillarbox). The cfg key `ScaleQuality` (default `best`, also `linear`/`nearest`) is only `SDL_HINT_RENDER_SCALE_QUALITY` for that stretch. There is no `SDL_WINDOW_ALLOW_HIGHDPI` or integer scaling, and no font/window scale call in the GUIScript API. Large screens are handled by the GUIScripts: `GUICommon.GetWindowPack()` picks a CHU pack by height (GUIW08/GUIW10/...), and windows are positioned (centred/anchored), never enlarged.
- **Area zoom:** `GameControl` has EE-style zoom in every game: the mouse wheel over the area steps 25%..155% in 5% steps (100% default; above 100 shows more of the map), unless the `Zoom Lock` var is 1. `Game.zoomLevel` restores it on load; actions `StoreZoomLevel`/`RestoreZoomLevel`. So readable GUI on a big screen = a moderate logical height (GUI enlarged by SDL) and, if the player wants more map, wheel zoom-out. Not yet tried in the DS port.
- **Default play resolution (installer-resolution-default, 2026-12-02):** `tools/resolution.py` picks the play cfg's Width/Height: height 768 (or the desktop's if smaller), width = height x desktop aspect, even, within 1024..5120 (1920x1080 and 2560x1440 -> 1366x768, 5120x1440 -> 2730x768). The desktop is read with `SetProcessDPIAware` + `GetSystemMetrics`; elsewhere it falls back to 1024x768. `DS_RES=WxH` or `install.py --res WxH` overrides it. The test cfg stays 1280x720 so scenarios don't depend on the monitor.
