# GemRB reference links and notes (for the darksun GameType)

Our binary is **GemRB 0.9.5 (commit b33f0e7)**, and its source is in `ref/gemrb-src`. The local GUIScripts, `doc/en/gemrb_ini.txt` and that source are authoritative. The web docs track master.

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
- iesh: https://github.com/gemrb/iesh. NearInfinity: https://github.com/NearInfinityBrowser/NearInfinity
- Forum: https://www.gibberlings3.net/forums/forum/91-gemrb/

## IESDP (target formats)
The source is cloned to `ref/iesdp` (action yml in `_data/actions`, triggers in `scripting/triggers/bg2triggers.htm`).
- File formats: https://gibberlings3.github.io/iesdp/file_formats/index.htm
- CHU: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/chu_v1.htm
- BCS: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/bcs.htm
- Actions: https://gibberlings3.github.io/iesdp/scripting/actions/index.htm
- Triggers: https://gibberlings3.github.io/iesdp/scripting/triggers/index.htm
- Objects: https://gibberlings3.github.io/iesdp/files/ids/bgee/object.htm
- Variables: https://gibberlings3.github.io/iesdp/appendices/variables.htm
- Scripting tutorial: https://www.pocketplane.net/tutorials/simscript.html

## Engine facts we depend on (verified in 0.9.5 source)
- **Custom GameType** works with no C++ changes. GemRB looks in `GUIScripts/<type>`, `override/<type>`, `unhardcoded/<type>`, and needs a game dir with `chitin.key` (an empty KEY is fine). A per-type `GameCheck.py` overrides the shared one.
- **Startup:** `Start.py` → `LoadGame(None)` → `SetupGame.CreatePlayer` → `EnterGame` → `Game.py`. The base GAM name = INIConfig basename. If the GAM area is empty, the `startare.2da` row `START_AREA` is used.
- **Area aux maps** are `<6 chars of WED>SR/HT/LM`, at size (w/16)×(h/12). The search-map meaning is set by `terrain.2da`.
- **ARE:** the song and rest headers are always read. Actor schedule is at 0x40, dialog at 0x48, CRE at 0x80. Info points are 0xC4 bytes. Travel regions fire only after a player click (`lastExit`/`IF_USEEXIT`).
- **WED:** wall groups = ceil(w/10)×ceil(2h/15) entries, required even when empty.
- **CRE:** the script name = death variable at 0x280.
- **avatars.2da TYPE 3** = two BAMs `PFX G1`/`G1E`, 48 cycles = 6 groups × 8 directions.
- **DLG:** root states have state triggers and run in trigger order, first true wins. Text-less transitions are evaluated **descending**, highest true wins. Actions are queued (BreakInstants) and run after the next state is shown.
- **IE `RandomNum()`** re-rolls on each evaluation.
- **Python API:** `ExecuteString(action, slot)` runs an IE action. `GameControlSetScreenFlags(SF_CENTERONACTOR)` centres the camera. `GetAreaInfo()` PositionX/Y = **mouse**, not the view. `SetTimer(cb, ms, repeats)`, where repeats=0 fires once.
- **No generic "call Python" action exists.** `FixEngineRoom()` → `Maze.CustomizeArea` is the only stock bridge.
