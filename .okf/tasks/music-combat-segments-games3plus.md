---
type: task
title: 'Games 3+: phrase-segmented music for smooth combat switches'
description: 'For the new Dark Sun games (3-8) only: cut each area and battle track into short phrase-length pieces with end pieces in a .mus playlist, so GemRB moves between exploration and combat music on a phrase boundary instead of cutting. Not for DS1 or DS2.'
status: draft
task_state: open
priority: 8
size: M
depends_on: []
touches: [tools/music_segments.py, .okf/conversion/music-conversion.md, tests/scenarios]
tags: [music, games-3-8]
verify_none: Filed before any game 3-8 build exists; the worker names its scenario in verify when one can run.
---

# Games 3+: phrase-segmented music for smooth combat switches

**Opened (user, 2026-12-18):** something close to Hades, where the music moves smoothly between exploration and combat. GemRB cannot seek inside a track or keep two tracks in sync, so this is the option that works on a released GemRB (players never get our own GemRB build): cut the music into short pieces and let the `.mus` playlist switch on a piece boundary. **Scope: games 3-8 only** (`D:\Downloads\gemrb\2e pdfs\adventure-series.md`). DS1 and DS2 keep their original music as it is ([Music conversion](/conversion/music-conversion.md), [ds2-music-director](/tasks/ds2-music-director.md)).

## Engine facts (master and v0.9.5 are the same here)
- A `.mus` playlist lists pieces. Each entry can name the piece that plays next (to loop or branch) and an end piece (`MUSImporter::OpenPlaylist`, `plugins/MUSImporter/MUSImporter.cpp`).
- **Soft switch** (`SwitchPlayList(name, false)` → `End()`): the current piece plays to its end, then its end piece, then the new playlist from entry 0. `MusicLoop::Load` queues what is left of the old piece first, so there is no gap. **A piece with no end piece is cut off (`HardEnd`)** even on a soft switch. So every piece needs an end entry.
- **Hard switch** stops at once and starts the new playlist.
- **Combat start is always a hard switch** in the engine: `Game::UpdateScripts` calls `ChangeSong(false, PartyAttack)` ("hard switch only at combat start", `core/Game.cpp`, line 1643 in v0.9.5). The switch back after combat (`CombatCounter` runs out after 150 ticks with no party attack) is soft. A new playlist always starts at entry 0, and the place in the exploration track is not remembered.
- `-2` in an area song slot means "use the day/night song"; `*` (star) means no song (`Map::PlayAreaSong`, `core/Map.cpp`).

## Approach (suggested)
**User decisions (2026-12-18):** cut points are where musical phrases end (no fixed piece length); combat start uses the game's own script for a soft switch (option b below) if that can be made to work, and falls back to (a) or (c) only if it cannot, with the reason recorded.

1. **Authoring convention** (write it into [Music conversion](/conversion/music-conversion.md) as a games 3-8 section): pieces cut where musical phrases end (a piece is one phrase, whatever its length), loop points, and an end piece (a short cadence or transition) for every piece. Each exploration playlist ends into a combat lead-in and each battle playlist ends into an exploration lead-in. Name the files to match `MUSImporter::PlayMusic`'s `<PL><piece>` folder rule.
2. **Combat start, chosen: (b) the game's own script.** Set the area's battle slot to the exploration playlist, so `IsCurrentPlayList` stops the engine's hard switch, and have the game's script make a soft switch to the battle playlist when combat starts (`StartSong` with no force, `core/GameScript/Actions.cpp`; a combat trigger such as `CombatCounter`). Hazards to check on v0.9.5 before building on it:
   - The engine's own `ChangeSong` at combat start may run after the script in the same tick. A soft `End()` clears `PLName`, so `IsCurrentPlayList(exploration)` would then be false and the engine would hard-switch back to exploration. Find an order or a trigger timing (e.g. the script switching a tick later, once the engine's one battle call is spent: `BattleSong < 2` in `Game::ChangeSong`) that avoids it.
   - At combat end the engine soft-switches to the day/night song by itself; check that it plays the battle piece's end piece first and does not fight the script.
   - Fallbacks, only if (b) cannot work: (a) accept the cut and open each battle playlist with a strong sting; (c) anything else found in `Map::PlayAreaSong` / `Game::ChangeSong`. Record why (b) failed.
3. **Cutter tool** `tools/music_segments.py`: given a rendered track and a list of cut points (bars or seconds, written by hand, no beat detection needed), write the piece files and the `.mus` playlist with next and end entries. Include a self-test that reads the playlist back the way `MUSImporter` parses it.
4. **Proof:** a harness scenario on a test-only playlist (not shipped in the DS1/DS2 override) that starts combat, ends it, and reads MUSImporter's `Playing <file>...` lines: when combat ends, the current piece and its end piece play before the exploration playlist starts. If the harness cannot load test-only music into a DS1/DS2 build without shipping it, park the scenario until a game 3 build exists and say so.

## Done when
The convention is in the concept, the tool writes a playlist GemRB loads, and a scenario (or, until a game 3 build exists, a recorded headless run) shows the piece order at combat start and end with the chosen combat-start option. No DS1/DS2 music or area files are changed.
