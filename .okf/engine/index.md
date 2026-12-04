# Engine

* [Dialog continue window](dialog-continue-window.md) - DSDialogUI re-anchors the continue/end window to the bottom of the message window on every open.
* [Dialog evaluation order](dialog-evaluation-order.md) - GemRB evaluates a state's triggers before the incoming transition's queued actions run.
* [Area transition screens](area-transition-screens.md) - What DS1/DS2 show and play on a region change (DS2 SPCH lines, candidate picture) and the GemRB load-screen hook.
* [DS2 CD audio tracks](ds2-cd-audio.md) - What plays each DS2 CD track 02-41: track = song + 1, the DJ.DAT director, the five FLI cinematics.
* [Esc guard](esc-guard.md) - DSEscGuard: a global Esc hotkey on GAMEWIN that prevents the engine assert after Esc.
* [GemRB custom GameType](gemrb-custom-gametype.md) - The 'darksun' GameType scaffold (GUIScripts, override tables, cfg files) that GemRB loads by type name.
* [GemRB facts (0.9.5 source)](gemrb-facts.md) - One entry per GemRB behaviour read in the 0.9.5 source: question, answer, file:line, master agrees or not. Grep it by action, trigger or function name before reading C++.
* [GemRB id tables](gemrb-id-tables.md) - Generated action.ids, trigger.ids, object.ids, ea.ids and script.2da overrides the darksun type needs.
* [GemRB practicalities](gemrb-practicalities.md) - Engine behaviours found the hard way (script passes, DLG order, ids, TLK, Esc crash, travel, clicks, hidden desktop input).
* [GemRB script execution](gemrb-script-execution.md) - GemRB script timing and queue rules that constrain how generated scripts are written.

## GemRB side map

Where each dsport subsystem lives on the GemRB side. Read the GemRB bundle page and the `doc/en` file before GemRB C++ source. Paths are absolute because they live outside this repo (see [GemRB reference](/reference/gemrb-reference.md)): bundle = `D:/Downloads/gemrb/gemrb/.okf/` (describes upstream master), doc = `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/` and source = `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/` (both GemRB 0.9.5, our binary). One row per line; cells list paths relative to those roots, `;`-separated, `-` for none. Each concept repeats its row as a `**GemRB side:**` line under its title.

| subsystem | dsport concept | GemRB bundle page | doc/en | source | bundle holds for 0.9.5 |
|---|---|---|---|---|---|
| GameType, cfg, ini flags | /engine/gemrb-custom-gametype.md | games/supported-game-types.md; config/gemrb-cfg.md; data/gemrb-ini-feature-flags.md; architecture/resource-search-path.md | gemrb_ini.txt; default_ini.txt | unhardcoded/; GUIScripts/ | ini flags: yes; others unchecked |
| ids tables, action/trigger binding | /engine/gemrb-id-tables.md | subsystems/gamescript.md; data/unhardcoded-tables.md | Tables/script.txt | core/GameScript/ | gamescript: differs; others unchecked |
| script timing and queues | /engine/gemrb-script-execution.md | subsystems/gamescript.md; architecture/main-loop.md; architecture/scriptable-hierarchy.md | Engine/Triggers.txt | core/GameScript/ | gamescript: differs; others unchecked |
| engine behaviours found the hard way | /engine/gemrb-practicalities.md | subsystems/gamescript.md; architecture/main-loop.md; subsystems/guiscript.md | EngineChanges.txt | core/ | gamescript: differs; guiscript: yes; main-loop unchecked |
| dialog evaluation | /engine/dialog-evaluation-order.md | subsystems/gamescript.md | - | core/DialogHandler.cpp | gamescript: differs |
| dialog windows (GUIScript) | /engine/dialog-continue-window.md | subsystems/guiscript.md; subsystems/gui-views.md | - | GUIScripts/MessageWindow.py; GUIScripts/GUICommonWindows.py | guiscript: yes; gui-views unchecked |
| hotkeys, Esc | /engine/esc-guard.md | subsystems/guiscript.md; subsystems/gui-views.md | - | core/GUI/GameControl.cpp | guiscript: yes; gui-views unchecked |
| load screens | /engine/area-transition-screens.md | subsystems/guiscript.md; subsystems/gui-views.md | - | GUIScripts/bg2/LoadScreen.py | guiscript: yes; gui-views unchecked |
| music | /engine/ds2-cd-audio.md | data/ie-file-formats.md | - | core/MusicMgr.h; plugins/MUSImporter/; plugins/OGGReader/ | formats: yes |
| music conversion | /conversion/music-conversion.md | data/ie-file-formats.md | - | core/MusicMgr.h; plugins/MUSImporter/ | formats: yes |
| BCS translation | /translation/gpl-script-translation.md | subsystems/gamescript.md | Engine/Triggers.txt | core/GameScript/ | gamescript: differs |
| translator internals | /translation/translator-internals.md | subsystems/gamescript.md | Engine/Triggers.txt | core/GameScript/ | gamescript: differs |
| DLG translation | /translation/dialog-translation.md | subsystems/gamescript.md; data/ie-file-formats.md | - | core/DialogHandler.cpp; plugins/DLGImporter/ | gamescript: differs; formats: yes |
| object triggers | /translation/object-triggers.md | subsystems/gamescript.md; architecture/scriptable-hierarchy.md | Engine/Triggers.txt | core/GameScript/ | gamescript: differs; others unchecked |
| party position checks | /translation/party-position-checks.md | subsystems/gamescript.md; architecture/scriptable-hierarchy.md | Engine/Triggers.txt | core/GameScript/ | gamescript: differs; others unchecked |
| resumable handlers | /translation/script-resumable-handlers.md | subsystems/gamescript.md; architecture/main-loop.md | - | core/GameScript/ | gamescript: differs; others unchecked |
| storage teleports (DestroySelf) | /translation/storage-region-teleports.md | subsystems/gamescript.md | - | core/GameScript/ | gamescript: differs |
| IE file writers | /conversion/ie-binary-formats.md | data/ie-file-formats.md; architecture/plugin-system.md; references/iesdp.md | - | plugins/ | formats: yes; others unchecked |
| actors (CRE, BAM) | /conversion/actor-conversion.md | data/ie-file-formats.md; references/iesdp.md | - | plugins/CREImporter/; plugins/BAMImporter/ | formats: yes; iesdp unchecked |
| areas (ARE, WED, doors, containers) | /conversion/area-conversion.md | data/ie-file-formats.md; architecture/scriptable-hierarchy.md; references/iesdp.md | Engine/Doors.txt; Engine/Containers.txt | plugins/AREImporter/; plugins/WEDImporter/ | formats: yes; others unchecked |
| items (ITM, slots) | /conversion/item-conversion.md | data/ie-file-formats.md; subsystems/effects-and-opcodes.md | Tables/itemtype.txt; Tables/slottype.txt; Engine/Usability.txt | plugins/ITMImporter/ | formats: yes; others unchecked |
| DebugMode logging | /testing/debugmode-flags.md | runbooks/debugging.md | - | core/Debug.h | unchecked |
| play-test harness | /testing/play-test-harness.md | subsystems/guiscript.md; runbooks/debugging.md | - | GUIScripts/ | guiscript: yes; debugging unchecked |
| dialog path tracing | /testing/dialog-path-tracing.md | subsystems/gamescript.md | - | core/DialogHandler.cpp | gamescript: differs |

**bundle holds for 0.9.5** (2026-12-04, gemrb-facts-for-ship): `yes` = the page's claims were checked against the 0.9.5 source; `differs` = a detail is master-only, listed under [Bundle pages on 0.9.5](/engine/gemrb-facts.md#bundle-pages-on-095); `unchecked` = not compared yet. Source-checked answers to specific questions: [GemRB facts (0.9.5 source)](/engine/gemrb-facts.md).
