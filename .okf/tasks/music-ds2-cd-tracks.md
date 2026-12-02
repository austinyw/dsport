---
type: task
title: 'Music: play DS2''s CD tracks for the DS1 tunes when the DS2 path is given'
description: 'DS2 reuses DS1''s music in a nicer arrangement (CD audio). When the user gives both game paths, the DS1 port plays the matching DS2 CD track instead of the OPL2 render; with DS1 alone it keeps the OPL2 render.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/music.py, tools/build_game.py, tests/scenarios/music_sound.json]
tags: [audio, music, ds2]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T05:30:00Z
---

# Music: play DS2's CD tracks for the DS1 tunes when the DS2 path is given

## Goal
A user who passes both `--source` (DS1) and `--ds2` gets the nicer music: each DS1 tune that DS2 re-arranged plays from DS2's CD audio (`MUSIC\TrackNN.ogg`). Without DS2, or for a tune DS2 has no version of, the OPL2 render stays.

**Result (2026-12-02): dropped, not built.** The user withdrew the instruction after hearing DS1's own General MIDI score: "the more I think about it, the more I think you should drop my instructions about DS2 music being used in DS1." See [music-gm-render](/tasks/music-gm-render.md).

## Context
- User instruction (2026-12-02, answering [music-sound-match](/tasks/music-sound-match.md)): the OPL2 renders "still sound awful" in all three A/B variants. "They basically re-used the music from DS1 for DS2, they just made it nicer. So optionally if they provide BOTH the DS1 and DS2 paths when porting, they should end up with the nicer music."
- [Music conversion](/conversion/music-conversion.md): the 23 DS1 GSEQs, where each plays, and the matches found so far against the user's DS2 MIDI rips on `Y:` (`08`~GSEQ 4, `11`~3, `10`~16, `06`~18, `04`~19, `02`~14, `12`~1). Those are re-arrangements (more channels, other instruments), so a match is by tune, not note for note. Whether a `Y:` file number is a CD track number is **not checked**.
- [DS2 CD audio tracks](/engine/ds2-cd-audio.md): tracks 02-41, song = track - 1, what plays each one, lengths. Tracks 22-36 are 60-65 s pieces, 37-41 cinematics.
- `tools/install.py --ds2` sets `DS_DS2`; `build_game.py` gets it as `DS2_DATA` (today only for portraits). The DS2 files are the user's own: copy them at build time, never commit them.
- GemRB plays `.ogg` music natively; check what the port's music lists need (the OPL2 route writes WAVs, stereo on purpose because GemRB plays mono at 2x).

## Approach
1. Build the map DS1 GSEQ (and section, if a GSEQ's sections are separate tunes) -> DS2 CD track. Start from the matches above; find the CD track for each `Y:` file (lengths, then an audio comparison: decode with `ffmpeg`, which is installed, and compare onset or chroma patterns against our render with numpy). Keep the map as a small data table with a confidence note per row.
2. Give the user the uncertain rows as short clips to confirm by ear (`needs-user` only if rows stay open; build the sure ones first).
3. In the build, when `DS2_DATA` has `MUSIC\TrackNN.ogg`, write the music lists so mapped tunes play the copied `.ogg`; unmapped tunes and builds without DS2 keep the OPL2 render. Looping: DS2 loops every track whole; check how DS1 looped the tune's sections.
4. Scenario: with DS2 present the arena's music resource is the `.ogg`; without it, the render.

## Done when
A build with `--ds2` plays DS2 CD audio for every mapped DS1 tune, a build without it is unchanged, `music_sound` passes both ways, and the user confirms in game.
