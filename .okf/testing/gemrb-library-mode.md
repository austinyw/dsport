---
type: reference
title: "GemRB as a library (logic ticks without a window)"
description: "What it takes to step DS1 game ticks headless through gemrb_core (UseAsLibrary=1), what breaks, and how fast it is."
status: draft
tags: [harness, testing, gemrb, performance]
resource: tools/lib_ticks/logic_poc.cpp
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# GemRB as a library (logic ticks without a window)

Proof of concept from task [gemrb-library-logic-runner](/tasks/gemrb-library-logic-runner.md), checked on the 0.9.5 ship tree (`gemrb-wt\ship`, build `gemrb-build\ship`). Run it with `tools/lib_ticks.py [area] [ticks] [action ...]`. The script builds `tools/lib_ticks/logic_poc.cpp` against the ship build with CMake, writes a `UseAsLibrary=1` cfg for `paths.GAME` and runs the driver. Set `DS_OUT=<main>\build` in a worktree that has no game build of its own.

## What a headless tick needs (beyond the GemRB docs example)
- **A GUI script engine object.** `UseAsLibrary` leaves `Interface::guiscript` null, but the core calls it without a null check: `pcf_xp` (`LUCommon.CanLevelUp`, on every PC), `Game::UpdateScripts` (`GUIWORLD.DeathWindow` when there is no party, `PartyReform`), `Clock.UpdateClock`, `LUCommon.ApplyFeats` and `LoadScreen.*`. The driver puts in a stub `ScriptEngine` that returns a null `Parameter` (`Value<T>()` is `T{}`) and counts the calls.
- **A GameControl.** `Scriptable::TickScripting` reads `core->GetGameControl()->Viewport()` and `Map::UpdateScripts` reads its dialogue flags, so the driver calls `Interface::StartGameControl` (no window or video is needed). A new GameControl has `DF_FREEZE_SCRIPTS` (8) set, and while it is set no actor script runs: clear it.
- `guiscript` and `StartGameControl` are private. The driver reaches them through member pointers made by explicit template instantiation, so it depends on the 0.9.5 class layout. A runner kept for a long time needs a small engine hook instead.
- **A party.** `Interface::LoadGame(nullptr)` loads the default GAM (`darksun.gam`) and its area, then `GameData::LoadCreature("protagon", 1)` adds Player1. Because the area loaded before the PC existed, add the PC with `Map::AddActor`. Pregen and custom parties are built in Python (`SetupGame.py`, `DSCharGenRules`), so a runner has to do that in C++.
- **One tick** is what `GlobalTimer::Update` does outside fades: `Map::UpdateEffects`, `Map::UpdateProjectiles`, `Game::AdvanceTime(1)`, `RealTime++`. Then `Game::UpdateScripts` runs, as `Interface::GameLoop` does.

## What breaks
- **Dialogs.** `BeginDialog` calls `Interface::SetCutSceneMode`, which calls `WindowManager::SetCursorFeedback` on a null window manager, and that is an access violation. The default start area D1RG2A crashes this way on its opening dialog, so anything with a dialog, a cutscene or input stays on the harness.
- Rules that live in Python (chargen, the rest window and dream, level-up) are not run: the stub answers them with defaults.

## The logic runner (2026-12-06, task gemrb-library-logic-runner-build)
`tools/lib_ticks.py run [--harness] <scenario or .json path> ...` runs logic-only scenarios in one `logic_runner.exe` process (`tools/lib_ticks/logic_runner.cpp`). `lib_ticks.to_commands` turns each scenario into tab-separated commands (`SCN`, `PARTY`, `PREGLOBAL`, `AREA`, `GLOBAL`, `ITEM`, `DO`, `TICKS`, `UNTIL`, `EXPECT`, `WATCH`, `INFO` for debugging, `END`) and prints SKIP with the reason for anything else. It handles `start.area/pos/pre_globals/globals/items/actions`, an integer `party`, `baf` (through `harness.compile_scripts`), `watch`, and `wait`/`do`/`until`/`expect` steps with one trigger string. Times in ms become game ticks (15 a second). `expect`/`until` run `GameScript::EvaluateString` with the current area as sender, as `GemRB.EvaluateString` does. `LIB_DEBUGMODE=8` logs GameScript actions (DebugMode bits, `core/Debug.h`).
- **Each scenario is a new game**: `Interface::LoadGame(nullptr)` again. It deletes the old game and clears the cache, and the runner keeps its one GameControl. `RUN fresh globals=1 gametime=36000` at every start, even after `baf_roundtrip` ran in the same process, shows that no globals leak. `Interface::QuitGame` cannot be used because it calls `SetCutSceneMode(false)` and crashes (see below).
- **Party**: party 0 is `protagon`. Party n is the rows of `dspregen.2da` for that party, as `SetupGame.CreateParty` builds them (CRE plus psionic SPLs). The kit abilities (`ResolveClassAbilities`) and the voice set are not added.
- **Needed beyond the PoC**:
  - `Map::InitActors` returns at once when `UseAsLibrary` is set (`core/Map.cpp:1967`), so the area's own actors have no map, and `Map::UpdateScripts` skips them (`GetCurrentArea() != this`). They never run a script or an ActionOverride. The runner calls `SetMap` itself for the start area. Since [library-runner-travel-and-steps](/tasks/library-runner-travel-and-steps.md) it patches the exported `Map::InitActors` to its own `SetMap` + `MarkVisited` loop, so an area a script travels to gets its actors during the load, as in the game (see "Travel and the game's start" below).
  - `Map::UpdateFog` on every tick, as `GlobalTimer::Update` does: `Map::SetPriority` activates only actors on visible cells.
  - The viewport is centred on Player1, with the harness's test cfg Width/Height.
- **Crashes are guarded**: engine calls run under SEH. An access violation prints `RUN crash`, then `RUN crashinfo` (address, read/write target) and up to 16 `RUN crashframe` lines (module+offset, function, file:line from the pdbs next to the binaries, via dbghelp `StackWalk64`), and `lib_ticks.py` restarts the runner with the next scenario.
- **Dialogs start** (2026-12-10, task [library-runner-death-crash](/tasks/library-runner-death-crash.md)): `BeginDialog` calls `Interface::SetCutSceneMode(false)` → `GameControl::SetCutSceneMode` → `WindowManager::SetCursorFeedback` on the null window manager (read of address 0). That crashed every script dialog: `StartDialogOverride` in D1RG04 (`creature_equipment`) and the narrator `d1nar000` (`DSNARR.bcs`, dialog `s051423d`) that D1RG27's Zombie DS235 spawns on death (`range_mirror`, whenever the dialog started before the scenario's last check: 2 of 3 runs). The runner patches the exported `SetCursorFeedback` to a no-op (`PatchExport`, as for `Map::InitActors`); the dialog then opens and freezes scripts (`RUN frozen ... dialog=1`), as in the game. Both scenarios pass (`range_mirror` 5/5).
- **Animations on game ticks** (task [gemrb-library-runner-anim-clock](/tasks/gemrb-library-runner-anim-clock.md)): a death waits for its animation. `Actor::CheckOnDeath` waits while the stance is `IE_ANI_DIE`, and `Actor::UpdateActorState` switches to `IE_ANI_TWITCH` only once the stance animation has `endReached`. Only `Actor::UpdateDrawingState` → `AdvanceAnimations` moves frames, and `Map::DrawMap` calls it. Three things kept the frames still on the runner, and the runner now fixes all three:
  - Nothing drew. `TickOnce` now calls `UpdateDrawingState` on every actor of the current area after `UpdateScripts`, as `DrawMap` does whether the actor is visible or not.
  - `Interface::IsFreezed()` is `!update_scripts`, and only `Interface::GameLoop` sets that flag, which the runner skips. While it is false, `Animation::NextFrame` holds every game animation as paused. `TickOnce` sets it the way `GameLoop` does (false only while a dialog has `DF_FREEZE_SCRIPTS`), through the same member-pointer trick as `guiscript`.
  - `Animation::NextFrame` times frames by `GetMilliseconds()` (`globals.h`: an inline `steady_clock::now()`, which reads msvcp140's `_Query_perf_counter`/`_Query_perf_frequency`). At runner speed a tick takes about 0.03 ms, against 66 ms for a 15 fps frame. At start the runner points those imports in `gemrb_core.dll`'s import table (and kernel32's `QueryPerformanceCounter`/`Frequency`) at a 15 Hz counter, and `TickOnce` steps that counter once per tick. Every `GetMilliseconds()` in the core then reads game time, one frame per tick, the same in every run. The runner prints `RUN clock stl=2 kernel32=1` and exits if the two STL imports are not found. The runner's own `setup_s`/`run_s` stay on wall time. This needs no engine change. An engine-side time source (an upstream PR) would only matter for GemRB's own library users.
  - Checked on `range_creature_pair` (`INFO DS260` after the `Kill`): stance 5 (DIE), then 9 (TWITCH) with `endReached` within 8 ticks, `STATE_DEAD` (0x800) by tick 16, and `Dead("DS260")` true.
  - **Combat hit frames** (task [gemrb-library-runner-combat-port](/tasks/gemrb-library-runner-combat-port.md)): `lib_ticks.py` now handles `combat` steps (evaluating each scenario's captured GemRB stdout with `harness.parse_combat` / `harness.eval_combat_expect`; `death` specs still skipped). Checked on `range_copy_loop`: Castle Guards walk up, swing, and land real hits (`[Attack/COMBAT]: ... [Hit]` / `[Missed]`, `[Actor/COMBAT]: 4` and `10 unknown damage taken`) in 231 ticks (`setup 0.91 s, run 9.58 s` vs `harness 23.9 s`).
- **Suite integration & survey** (2026-12-07, task [library-runner-logic-suite](/tasks/library-runner-logic-suite.md)):
  - Scenarios marked `"runner": "lib"` run headless in one `logic_runner.exe` batch inside `harness.py --all`, `harness.py --gate`, and single-scenario `harness.py <name>` (writing one shared receipt with windowed scenarios); pass `--windowed` to force the old windowed harness path. `lib_ticks.py` now supports both DS1 and DS2 (`--ds2`) and skips CMake rebuilds when `logic_runner.exe` is already up to date.
  - **9 scenarios moved to `"runner": "lib"`** (all 9 proven PASS on the runner and FAIL when an expect is broken):
    - DS1 (8): `baf_roundtrip`, `creature_items`, `init_arm_sets`, `phys_damage_kill`, `pickup_given`, `range_copy_loop`, `range_creature_pair`, `set_area_script` (19.8 s batch vs ~100 s windowed serial). `creature_equipment` crashed on its dialog at tick 4 until the `SetCursorFeedback` no-op (see "Dialogs start"); it moved on 2026-12-10 ([library-runner-creature-equipment](/tasks/library-runner-creature-equipment.md): PASS 3/3 in 15 ticks, ~0.3 s setup; FAIL with its wield and AC expects inverted).
    - DS2 (1): `ds2_faction_matrix`.
  - **Full suite survey** (`lib_ticks.to_commands` over all 163 DS1 + 28 DS2 scenarios, 2026-12-07):

    | Game | Runs as is | Needs runner feature (non-UI) | Needs UI / dialogs / shots |
    |---|---|---|---|
    | DS1 (163) | 9 (8 pass + 1 dialog crash: `creature_equipment`, passes and moved since 2026-12-10) | 21 (`py` 9, `journal` 5, `move` 1, `jump` 1, `log`/`no_log`+`py` 2, `expect`+`py` 1, `click/recenter`+`py` 1, `py/retry` 1) | 133 (`shot` 91, `continue` 71, `say` 53, `dialog` 50, `talk` 24, `click` 23, `press` 14, `key` 10, ...) |
    | DS2 (28) | 1 (`ds2_faction_matrix`) | 7 (default start area + travel `SetMap`: `ds2_death_clone_loot`, `ds2_death_give`, `ds2_pc_death`; `log`: `ds2_shake`; `journal`: `ds2_journal`; `py`/`move`: `ds2_spell_conditions`, `ds2_walk`) | 20 (`shot` 11, `dialog` 11, `click` 8, `continue` 7, `say` 5, ...) |

  - Follow-up filed for default start area + area-travel `SetMap` (which unlocks the quarantined D2RG44 scenarios `ds2_death_clone_loot` and `ds2_death_give`) and missing non-UI steps: [library-runner-travel-and-steps](/tasks/library-runner-travel-and-steps.md).
- **Travel and the game's start** (2026-12-08, task [library-runner-travel-and-steps](/tasks/library-runner-travel-and-steps.md)). Each item was missing in the runner because it lives in `Interface::GameLoop`, `GlobalTimer::Update` or a GUI script, which the runner skips:
  - **No `start.area`**: `AREA` with an empty name is Player1's `AreaName`. `LoadCreature` joins the party with `JP_INITPOS`, so `Game::InitActorPos` has placed it at `startare.2da`/`startpos.2da` (DS2: `D2RG32`). A `start.pos` without `start.area` is still skipped. DS1's table names `AR0100`; DS1's real start comes from its scripts, so DS1 scenarios keep naming their area.
  - **Text screens**: `TextScreen()` pauses the game (`DF_FREEZE_SCRIPTS`) and sets `EF_TEXTSCREEN`; `Interface::HandleEvents` then runs `TextScreen.StartTextScreen`, which the runner's stub does not. DS2's new-game script opens `D2INTRO` on its first line, so every actor script stayed frozen (Player1 ran no `do` step; the area, which runs before the freeze check in `Map::UpdateScripts`, did). After each tick the runner clears `EF_TEXTSCREEN` and unpauses (`PF_QUIET|PF_FORCED`), as the port's script does with the test cfg's `SkipIntroVideos`; `RUN textscreen <name> closed`.
  - **Area switch**: `GameLoop` calls `GameControl::ChangeMap(first selected PC)` every frame; that is what makes a `LeaveAreaLUA` on Player1 the current area. The runner does it at the start of each tick (Player1 when nobody is selected) and centres the viewport on Player1 in the new area (`RUN travel <area>`).
  - **Actors of a travelled-to area**: the travel loads the area inside `Game::UpdateScripts`, whose map loop gives it its first update in the same tick, and a just-loaded area's script runs on that first tick only (`Scriptable::TickScripting`, then every 16). The `Map::InitActors` patch (above) gives the actors their map before that run.
  - **Fades**: `GlobalTimer::Update` steps the fade each tick and runs no scripts and no game time while a fade or shake is on. The runner skipped it, so a fade never ended, and `Scriptable::ProcessActions`, which stops after each action while `IsFading()`, ran a response one action per tick: D2RG44's arrival block (`FadeToColor` first, ~60 actions) took ~50 ticks instead of 2, and `ds2_death_give`'s check 8 ticks after arrival failed. `LibTimerStep` now does `DoStep(1)` and `DoFadeStep`'s counter arithmetic (its `WindowManager::FadeColor` writes left out; fields reached by member pointers) and skips the tick's scripts and game time while fading or shaking, as the game does.
  - **Steps**: `move` / `jump` (`PARTYDO`: `MoveToPoint` / `JumpToPoint` on every PC; a move then waits its `time`, default 3 s), `log` / `no_log` (the regex over the scenario's captured GemRB log, as `harness.report` over `run.log`; since [ds2-shake-log-race-residual](/tasks/ds2-shake-log-race-residual.md) the runner drains GemRB's logging thread before each `RUN end`, so no line of the scenario comes after it). A scenario's `"debugmode"` goes into the runner cfg (GemRB reads it at start only; `SetDebugMode` is not exported), so `run_batch` runs each `debugmode` value in its own process. `journal` is not done: no scenario has it as its only blocker.
  - **Moved to `"runner": "lib"`** (each 3/3 passes, and fails with its last check inverted): DS1 `cell_door`; DS2 `ds2_pc_death`, `ds2_shake`, `ds2_death_give`, `ds2_death_clone_loot` (the last two out of quarantine: no load timeout on the runner; 54 and 41 ticks, 8 s and 3 s).
  - **`range_mirror` stayed windowed** (a crash on the zombie's death, 2 of 3 runs on main's runner too): moved to `"runner": "lib"` by [library-runner-death-crash](/tasks/library-runner-death-crash.md) (the narrator's dialog, see "Dialogs start" above).

## Speed (2026-12-05)
- D1RG03 with one PC: 10-28 ms per 1000 ticks, which is about 2400-6300 times real time (1000 ticks are 66.7 s of play). Start-up takes 1.3-2.9 s (engine init, GAM, area).
- The harness `rest_clock` run in the same area takes 20 s wall clock (18.1 s from start to done).
- A logic-only scenario would take about 2 s instead of 13-20 s. Nearly all of that is start-up, which one process could pay once for many scenarios.
- Measured with the runner (2026-12-06, the machine shared with other workers). Each pair is runner new game + area load / scenario ticks, then the same scenario alone on `harness.py`:

  | scenario | runner setup | runner ticks | harness |
  |---|---|---|---|
  | `set_area_script` | 2.92 s | 0.01 s | 9.9 s |
  | `baf_roundtrip` | 2.26 s | 0.05 s | 16.4 s |
  | `init_arm_sets` | 1.75 s | 0.01 s | 10.2 s |
  | `creature_items` | 4.24 s | 0.07 s | 11.6 s |
  | `pickup_given` | 0.83 s | 0.01 s | 11.8 s |

  The whole batch took 12.6 s in one process, engine init included. The five harness runs took 59.9 s one after another, so the runner is about 5 times faster. Almost all of its time goes to `LoadGame` and loading the area (D1RG29 is the slowest). Ticking takes almost no time.

## Live session over MCP (2026-12-12, task [gemrb-live-mcp](/tasks/gemrb-live-mcp.md))
`logic_runner <cfg> -` is an interactive mode: commands come from stdin, every command applies at once (no `SCN`
needed; `NEW` starts a game), and each reply ends with `RUN ready`, written after the command's GemRB log lines
(`DrainLogs`). Batch mode is unchanged. Extra commands: `ACTORS` (one `RUN actor` line per actor of the current area:
script name, name, position, HP, EA, general, race, class, level, state, stance, party slot, queued actions, dialog,
override script), `ACTOR who` (that line plus AC, global id, all script slots, current action id, its locals and every
filled inventory slot, the equipped weapon slot marked), `GLOBALS [prefix]`, `EVAL who trigger` (a trigger in the
context of an actor or the area), `DOAS who action` (`DO` by script name) and `AREAINFO`. `who` is `0`/`area`,
`PlayerN` or a slot number, or a script name in the current area. The action queue is reached through the same
member-pointer trick as `guiscript` (`Scriptable::actionQueue` is protected).

`tools/gemrb_mcp.py` serves it to Claude Code as the MCP server `gemrb-live` (`.mcp.json`, stdlib only, `--selftest`).
It keeps one runner per game (`ds1`, `ds2`) on the main checkout's build, starts it on the first `load`, and stops it
after 15 idle minutes. `mainbuild.game_running` counts a `logic_runner.exe` with a cfg under `build/` as a running game,
so a swap waits for it. Tools: `load` (a scenario's start fields), `areainfo`, `actors`, `actor`, `globals`,
`set_global`, `eval`, `py` (Python, below), `do`, `tick`, `until`, `restart`. When the runner dies, the reply carries the last GemRB log lines
(for example `FillSlot(SLOT_WEAPON)` in DS1: `[Inventory/FATAL]: Invalid slot: -1!`, exit 1).

Speed, same machine (2026-12-12): the windowed harness takes 7.0-11.2 s per run of `set_area_script`,
`creature_items` and `range_creature_pair`. On the runner they take 0.2-0.5 s each, a `load` takes 0.25-0.6 s, and a
query or a 150-tick step takes milliseconds to 0.35 s. It is for exploring, not proof: what it finds still becomes a
scenario that the harness runs from a fresh game.

Use in the first 66 worker runs (2026-12-12, [gemrb-live-usage-review](/tasks/gemrb-live-usage-review.md)): 3 calls,
from one run (`load`, then `actors` to find which actor owns a script). The runs that skipped it needed Python
values (combat details, class names), which the stubbed script engine can't give.

Python on demand (2026-12-12, task [gemrb-live-python-eval](/tasks/gemrb-live-python-eval.md)): the runner's `PY code`
(and `PYHEX hex`, the code as hex-encoded UTF-8, which the MCP tool sends) loads the real GUIScript plugin on first
use with `MakePluginHolder<ScriptEngine>(IE_GUI_SCRIPT_CLASS_ID)` and `Init()`: library mode still loads every
plugin, only `Interface::Init` skips making the engine. `lib_ticks.write_cfg` sets `GUIScriptsPath` to the build's
`gui`/`gui-ds2`, so `Main.py` and the DS modules import. It is a side engine: `Interface::guiscript` stays the stub,
so the core's own calls (`pcf_xp`, `LoadScreen.*`, ...) behave exactly as in batch runs and a session with `py` ticks
as the scenarios do. The code runs as the REPL does (a trailing expression gives `RUN py <repr>`, else `RUN py ok`,
an exception `RUN py error <traceback joined by " | ">`); the reply goes straight to fd 1, since `Main.py` sends
`sys.stdout` to the GemRB log. Init takes 0.14-0.24 s, later calls milliseconds. Checked on the three runs that
skipped the server: `GemRB.GetCombatDetails(1, 0)` on DS2 (ToHitStats, AC, APR), `DSRecord.Classes(1)` /
`DSRecord.Lines(1)` on DS1, `DSPsionics.MaxPSP(1)` / `GetPSP(1)`. What breaks: creating a window
(`GemRB.LoadWindow`, `GemRB.CreateView(id, 255, ...)`) ended the runner with 0xc0000005, so after Init the runner
replaces those (and `EnterGame`, `QuitGame`, `LoadGame`, `SaveGame`, `SetNextScript`, which act through the
`GameLoop` the runner never runs) with functions that raise `RuntimeError`. `DSRecord.Open(1)` now fails with that
error instead of a crash; a non-window view (`CreateView` of a scrollbar, `Main.py`'s `SBGLOB`) still works.
