---
type: task
title: 'DS2 music: give each DS2 area its playlists'
description: 'Once DS2 areas are built, run tools/ds2music.py in the DS2 build and point each area''s day/night and battle song slots at its ds2r/ds2x and ds2b playlists; prove it with a scenario.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-start-new-game.md, /tasks/ds2-music-director.md, /tasks/harness-silent-audio.md]
touches: [tools/build_game.py, tools/ds2music.py, tests/scenarios]
tags: [audio, ds2]
verify: [ds2_music_area]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# DS2 music: give each DS2 area its playlists

## Goal
A DS2 area plays its region's exploration playlist on entry and a combat playlist in battle, as [DS2 CD audio tracks](/engine/ds2-cd-audio.md) lays out.

## Context
- [ds2-music-director](/tasks/ds2-music-director.md) wrote `tools/ds2music.py`: `write(DS2_DATA, <game>/music)` copies the OGGs to `music/DS2/` and writes every `ds2*.mus`; the playlist names and rules are in the concept. Nothing calls it yet: the port builds no DS2 areas ([Phase 5](/tasks/phase-5-ds2.md)), and the user dropped DS2 music in the DS1 game ([music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md)), so the DS1 build must not ship the 95 MB of OGGs.
- A one-off probe (2026-12-02) in the DS1 build with the playlists copied in by hand showed GemRB loading `ds2r01.mus` / `ds2b2.mus`; whether it then plays `DS2/DS2T19` could not be seen, since the harness runs without audio ([harness-silent-audio](/tasks/harness-silent-audio.md)).
- Open mapping: RGN file number -> DJ region id. The concept says RGN038/039/03A share region 56 (0x38) and RGN042 is 0x42; check each RGN's region id where the DS2 loader reads it. Regions without records get `ds2x<id % 9>`.
- Battle: GemRB has one battle slot per area; DS2 picks a bucket by intensity. Start with `ds2b2` (mid) everywhere, or pick by the area's encounter strength if the DS2 translator knows it.
- Cinematics `ds2fli<n>` belong to [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md) / [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md); `ds2title` to the DS2 start menu.

## Done when
A DS2 scenario entering a region logs `MUSImporter ... Playing DS2/DS2Tnn` for its theme, and a battle switches to a `ds2b` track.

## Depends on
- [Phase 5: Dark Sun 2](/tasks/phase-5-ds2.md)
- [DS2 music from the CD tracks](/tasks/ds2-music-director.md)
- [Harness: silent audio](/tasks/harness-silent-audio.md)

## Result (2026-12-10)
- Result: `build_ds2.py` Stage A runs `ds2music.write` into `bin/music` (21 playlists, Stage B copies them to the game's `music/`), writes `songlist.2da` (`ds2music.songlist`) and sets each ARE's song slots with `ds2music.area_songs`: day = night = the region playlist (`ds2r<rr>`, else `ds2x<region % 9>`; RGN039/03A use region 0x38), battle = `ds2b2`. `--selftest` ok (17 checks).
- Scenario `ds2_music_area` (new game in D2RG32 -> `ds2x05` plays `DS2/DS2T17`; a hostile Draxan switches to `ds2b2` and a track 03/07/10): `harness.py --prove` main's game FAIL 2/6, this build PASS 6/6.
- Follow-up proposed: [ds2-combat-music-level](/tasks/ds2-combat-music-level.md) (pick ds2b1/b3 by COMBAT_MUSIC_LEVEL).
