---
type: reference
title: "Profiling with Tracy"
description: "How to build GemRB with Tracy, profile a harness scenario, and what the first D1RG27 profile showed: area load is dominated by byte-wise BCS parsing."
status: draft
tags: [performance, tooling, gemrb, tracy]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T17:00:00Z
sources:
  - id: tracy
    resource: https://github.com/wolfpld/tracy
    title: "Tracy profiler (v0.12.2, the version GemRB fetches)"
  - id: add-zones
    resource: tools/tracy/add_zones.py
    title: "dsport's extra zones and MSVC fixes for the GemRB source"
---

# Profiling with Tracy

GemRB has Tracy hooks behind the CMake option `USE_TRACY` (GemRB `CMakeLists.txt`). It fetches Tracy v0.12.2 with FetchContent and builds `Tracy.dll`. Zones are written `TRACY(ZoneScoped);` (macro in `core/Platform.h`, empty without Tracy). Our shipped `gemrb.exe` is a prebuilt binary without Tracy, so profiling needs a separate GemRB build from source. Never build over the shipped install.

## Layout (all outside the repo)
Workspace layout: [Repository layout](/reference/repository-layout.md#workspace-outside-the-repo-since-2026-12-01). Since 2026-12-01 (gemrb-folder-layout):
- Source: a worktree of the GemRB clone, `D:\Downloads\gemrb\gemrb-wt\tracy` (branch `tracy` from `ship`, i.e. b33f0e7, the shipped binary's commit), patched by `tools/tracy/add_zones.py`. Not created yet: create it with `git -C D:\Downloads\gemrb\gemrb worktree add -b tracy D:\Downloads\gemrb\gemrb-wt\tracy ship` before the next rebuild. (The old patched copy, `gemrb-tracy\src`, and its CMake folders were deleted in the move.)
- `D:\Downloads\gemrb\gemrb-build\tracy\`: the CMake build (not there yet, see above). `D:\Downloads\gemrb\gemrb-build\tracy-install\`: the installed result, still usable. It has its own `plugins/` and junctions `Dark Sun`, `Dark Sun 2` (to `D:\Downloads\gemrb\games\...`) and `Shaders` (to `D:\Downloads\gemrb\Shaders`). Until 2026-12-01 they pointed at the long-gone `D:\Downloads\gemrb-win32-b33f0e7`: check them with `Get-ChildItem -Force | Where-Object LinkType` after moving a folder.
- `D:\Downloads\gemrb\gemrb-build\tracy-viewer\`: Tracy 0.12.2 Windows tools (`tracy-profiler.exe` GUI, `tracy-capture.exe`, `tracy-csvexport.exe`) from the Tracy release zip.
- `D:\Downloads\gemrb\gemrb-build\vcpkg_installed\` (manifest `..\vcpkg.json`): the vcpkg dependencies (x64-windows, python 3.10), about 2 GB, shared by every GemRB build.
- `D:\Downloads\gemrb\profiles\`: the `.tracy` captures, their CSV exports and the old build logs.

## Build recipe
Toolchain: VS 2022 BuildTools (MSVC 14.44) with its bundled vcpkg, and **`C:\Program Files\CMake\bin\cmake.exe` (3.25)**. Configure and build with the same cmake. VS's bundled cmake 3.31 fails on a tree configured by 3.25 with "No preprocessor test for CrayClang".
```
python tools/tracy/add_zones.py D:/Downloads/gemrb/gemrb-wt/tracy/gemrb
cmake -S D:/Downloads/gemrb/gemrb-wt/tracy -B D:/Downloads/gemrb/gemrb-build/tracy -G "Visual Studio 17 2022" -DUSE_TRACY=ON -DSDL_BACKEND=SDL2 -DOPENGL_BACKEND=None ^
  -DCMAKE_TOOLCHAIN_FILE="C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/vcpkg/scripts/buildsystems/vcpkg.cmake" ^
  -DVCPKG_TARGET_TRIPLET=x64-windows -DVCPKG_INSTALLED_DIR=D:/Downloads/gemrb/gemrb-build/vcpkg_installed -DCMAKE_INSTALL_PREFIX=D:/Downloads/gemrb/gemrb-build/tracy-install
cmake --build D:/Downloads/gemrb/gemrb-build/tracy --config Release -- /m
cmake --install D:/Downloads/gemrb/gemrb-build/tracy --config Release
```
- Pass `VCPKG_INSTALLED_DIR` as an absolute path. The first configure used an unexpanded shell variable, and its vcpkg tree landed in a worktree's `.okf/$T/`. `tracy-install` is not affected because the DLLs were copied into it.
- Two MSVC fixes are in `add_zones.py`. A SHARED Tracy client exports nothing on MSVC, so it is built with `TRACY_EXPORTS` and passes `TRACY_IMPORTS` to its consumers. SDLVideo's GPU zones are dropped because `TracyOpenGL.hpp` is included before the GL declarations. CPU zones and `FrameMark` stay.
- A plugin that gets zones must link Tracy (`add_zones.py` appends it to that plugin's CMakeLists).

## Running a profile
1. Point the worktree's cfgs at the Tracy install: with `DS_GEMRB=D:\Downloads\gemrb\gemrb-build\tracy-install`, call `build_game.write_cfgs()`. `GemRBPath` and `PluginsPath` are written into `build/darksun-ds1*.cfg`, and stale ones silently load the shipped (non-Tracy) plugins. Check run.log for `Loading Plugins from ...gemrb-build\tracy-install\plugins`. Run `write_cfgs()` again without `DS_GEMRB` afterwards.
2. Start the capture, then the scenario (Tracy keeps all data until a client connects, so the order does not matter much):
   `tracy-capture.exe -o D:\Downloads\gemrb\profiles\d1rg27.tracy -f` and, with `DS_GEMRB` set, `tools/harness.py <scenario>`. The capture ends when GemRB exits. For an interactive look, open `tracy-profiler.exe` and connect to localhost while the game runs (or open the `.tracy` file).
3. Statistics without the GUI: `tracy-csvexport.exe x.tracy` (one row per zone name: count, total, mean, max) and `-u` (one row per zone instance with start time and `ZoneValue`/`ZoneText` in `value`). Nesting is not exported. Attribute child zones by start time inside the parent's span.
4. For a cold load, empty `build/cache/` first. It holds the decompressed BIFs (`*.cbf`), but they barely mattered here.

Zones dsport adds: `Game::LoadMap` (area resref as text), `AREImporter::GetMap` plus sequential phase zones inside it (`wed`, `minimap`, `new Map`, `area script`, `Loading regions/actors/doors/...`, via the Tracy C API so that one phase ends where the next begins), `WEDImporter::GetTileMap`, `TISImporter::GetTile`, `AREImporter::GetActor/GetDoor/GetAreaAnimation`, `Game/Map::UpdateScripts`, `GameScript::Update`, `Condition/Trigger::Evaluate` (trigger id as value), `Response::Execute`, `GameScript::ExecuteAction` (action id as value), `Map::DrawMap`, `DialogHandler::InitDialog`.

## First profile: entering D1RG27 (2026-11-28)
Scenario: start in D1RG27 and idle for 15 s (Mow's greeting dialog opens, so script rounds stop and the idle part shows drawing only). A harness run always loads the new-game start area **D1RG2A** first and then moves to the scenario's area.

| | before | buffered BCS read (experiment) |
|---|---|---|
| LoadMap D1RG2A | 2271 ms, of which the area script is 2077 ms | 239 ms (area script 86 ms) |
| LoadMap D1RG27 | 669 ms: regions 291, actors 268, WED 132 | 251 ms: regions 16, actors 40, WED 129 |

- **Area load is BCS parsing.** `D1RG2A.BCS` is 2.77 MB (3378 blocks). D1RG0B, D1RG1D, D1RG0A and D1RG28 are 0.9 to 1.8 MB, and actor/infopoint scripts add more. `GameScript::CacheScript` parses the BCS straight from a `FileStream`. `DataStream::ReadLine` reads one byte per virtual `Read()`, and each read is an `fread` call, about 0.7 µs each. Reading the whole resource into a `MemoryStream` first (`tools/tracy/buffered-bcs.patch`, 7 lines in `CacheScript`) makes it about 10 times faster, and the scenario still passed. Parsed scripts stay in `BcsCache` while referenced, so this is mostly a first-entry cost.
- After that: WED/TIS tilemap 130 ms for D1RG27, of which TIS tile decoding is 66 ms over 8653 tiles. Doors, spawn points and MakeTileProps each take only a few ms.
- Drawing is not a hot spot: about 115 fps in a 1280×720 window. The frame time is mostly `SDL_RenderPresent` waiting (6.5 ms per frame). `Map::DrawMap` averages 0.26 ms and `View::Draw` 0.07 ms.
- Script rounds were not measured here (the dialog paused them); see [Script rounds in D1RG06](#script-rounds-in-d1rg06-script-round-profile-2026-12-01).

## Smaller D1RG2A script (area-script-size, 2026-12-01)
Scenario `area_init` (starts in D1RG2A, goes to D1RG2B and back) on the Tracy build, stock byte-wise BCS reading. "Before" is main's D1RG2A.BCS (3.65 MB by then) copied into the same build; "after" is the shared dialog-call units (0.66 MB; [translator internals](/translation/translator-internals.md), dialog calls).

| | before | after |
|---|---|---|
| LoadMap D1RG2A (new game) | 3151 ms, area script 2823 ms | 853 ms, area script 533 ms |
| LoadMap d1rg2a (back from 2B) | 3282 ms, area script 2810 ms | 1042 ms, area script 539 ms |

Captures: `D:\Downloads\gemrb\profiles\area-script-size-{before,after}.tracy`. The cost stays proportional to BCS bytes; the next largest scripts are responses-heavy ([init-shared-tail](/tasks/init-shared-tail.md)).

## Script rounds in D1RG06 (script-round-profile, 2026-12-01)
Scenario `tools/tracy/script_rounds.json` (kept out of `tests/scenarios`, so not in `--all`): start in D1RG06, the built area with the most actors (101 in the ARE; next are D1RG29 with 61 and D1RG28 with 42), at the actors' median position (3762, 1923), and idle 20 s. No dialog opens. Summary: `tools/tracy/script_round_stats.py <capture>-u.csv build/ds1/override d1rg06` counts only zones after D1RG06's LoadMap and names the ids from `trigger.ids`/`action.ids`. Capture: `D:\Downloads\gemrb\profiles\script-rounds-d1rg06.tracy` (with `.csv`, `-u.csv`).

**Script rounds are cheap.** Over 23.2 s (333 AI ticks, about 15 per second):

| zone | count | total | per call |
|---|---|---|---|
| `Game::UpdateScripts` (one per tick) | 334 | 81 ms | mean 0.24 ms, p95 0.34 ms, max 7.2 ms |
| `GameScript::Update` | 4633 (200/s) | 39 ms | 8 µs |
| `Trigger::Evaluate` | 19329 | 38 ms | 2 µs |
| `GameScript::ExecuteAction` | 45 | 0.2 ms | 4 µs |
| `Map::DrawMap` (per frame, for scale) | 3333 | 1952 ms | 0.59 ms |

So scripts take about 3.5 ms per second of game time, under 0.4 % of a core and a twentieth of the map drawing. Nearly all script time is trigger evaluation; actions hardly run while idle (43 SetGlobal, 2 SetDialog).

Top triggers by time: `AttackedBy` 48 % (2107 calls, 8.6 µs each: it matches an object), `Global` 38 % (12409 calls, 1.2 µs), `See` 7.5 % (2252 calls, 1.3 µs), the rest under 2 % each (`WalkedToTrigger`, `InMyArea`, `StateCheck`, `PartyRested`, ...). Nothing here is worth an engine or translator change; if a later area with heavy combat scripts runs slowly, profile it with the same scenario and script.

Follow-ups: [Buffered BCS loading](/tasks/bcs-buffered-read.md) (engine fix, needs a decision), [Giant area scripts](/tasks/area-script-size.md) (port-side size), [Script round profile](/tasks/script-round-profile.md).
