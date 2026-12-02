---
type: task
title: 'DS2 music from the CD tracks'
description: 'Play DS2''s CD tracks in the port as the original does: exploration and combat pools from DJ.DAT, region 1''s own track, and the FLI cinematics'' tracks.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/music-and-sound.md]
touches: [tools/ds2music.py]
tags: [audio, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# DS2 music from the CD tracks

## Goal
DS2 areas play the original's music: from the user's GOG `MUSIC\TrackNN.ogg` (track = song + 1), exploration songs 11-20 (region 1 always track 19), combat songs 1-10 by intensity, and tracks 37-40 with the cinematics `1.FLI`-`4.FLI`.

**Result (2026-12-02): the music side is done; the area hookup moved to [ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md).** The port builds no DS2 areas yet ([Phase 5](/tasks/phase-5-ds2.md) is still an epic), so the "Done when" scenario cannot exist yet. `tools/ds2music.py` parses `DJ.DAT` and writes GemRB MUS playlists over the unchanged OGGs (`music/DS2/DS2Tnn.ogg`): per-region exploration (theme, then the class-2 songs), three combat buckets, title, five cinematics; `--selftest` passes 13 checks against the user's DJ.DAT. A one-off harness probe in the DS1 build (playlists copied in by hand, not committed) logged `MUSImporter: Loading ...ds2r01.mus` and `...ds2b2.mus`. `Playing DS2/DS2Tnn` cannot show, because the harness runs GemRB with `-q` (no audio): [harness-silent-audio](/tasks/harness-silent-audio.md). Not wired into `build_game.py`: the DS1 game must not ship DS2's 95 MB of tracks ([music-ds2-cd-tracks](/tasks/music-ds2-cd-tracks.md), dropped by the user). Layout and playlist names: [DS2 CD audio tracks](/engine/ds2-cd-audio.md).

## Context
- The mapping and DJ rules: [DS2 CD audio tracks](/engine/ds2-cd-audio.md). Tracks loop until something else plays.
- DS1's path ([Music and sound](/tasks/music-and-sound.md), `tools/music.py`) renders XMI to WAV playlists with `songlist.2da` and ARE song slots; DS2 needs no synthesis, only OGG to the format GemRB plays, and a per-region choice (GemRB has day/night/battle slots per area, not a random pool, so pick one exploration track per region or rotate through `.mus` playlists).
- Tracks 22-36 are never played by the original 1.10 ([ds2-cd-class2-trigger](/tasks/ds2-cd-class2-trigger.md)); the user decided to keep them in (2026-12-02, [ds2-class2-songs-decision](/tasks/ds2-class2-songs-decision.md)): build the class-2 pool as DJ.DAT lays it out (after a region's theme, a class-2 song by region, chance B and bucket C; [DS2 CD audio tracks](/engine/ds2-cd-audio.md)), e.g. as extra entries of the area's exploration playlist.

## Done when
A DS2 scenario entering a region logs its music starting and a battle switches to a combat track.

## Depends on
- [Music and sound](/tasks/music-and-sound.md)
- The DS2 port as a whole: DS1 comes first ([Port decisions](/decisions/port-decisions.md)).
