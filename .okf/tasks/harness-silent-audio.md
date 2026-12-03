---
type: task
title: 'Harness: a silent audio driver so music playback shows in the log'
description: 'The harness starts GemRB with -q (no audio), so MUSImporter never logs "Playing <file>" and a scenario can only check that a playlist was loaded, not that its sound file resolved. Run with a real but silent driver instead.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/harness.py]
tags: [testing, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Harness: a silent audio driver so music playback shows in the log

## Goal
A scenario can expect `MUSImporter ... Playing <PL>/<file>` (the sound file of a playlist entry was found and loaded), without any sound reaching the user's speakers (the user watches videos while tests run).

## Context
- `tools/harness.py` `run()` starts `gemrb.exe -q`: AudioDriver none. MUSImporter::PlayMusic logs `Playing {}` only when the SoundMgr resource was found **and** the driver is not `none` (ship source `plugins/MUSImporter/MUSImporter.cpp` PlayMusic), so today even DS1's `dm02_1.mus` logs only `Loading`. Found by [ds2-music-director](/tasks/ds2-music-director.md) (2026-12-02).
- Idea: drop `-q`, set `AudioDriver = sdlaudio` in the test cfg and `SDL_AUDIODRIVER=dummy` in the GemRB process env (the harness `Proc` takes `env`); check that nothing is audible and that OpenAL is not picked instead. Make it opt-in per scenario (`"audio": true`) if it slows runs or adds flakes.

## Done when
`music_sound` also expects `Playing dm02_1/dm02_1A` (or the file its first entry names), and a run is silent.

## Outcome (2026-12-03)
- A scenario key `"audio": true` drops `-q`, sets `AudioDriver=SDLAudio` in the run cfg and `SDL_AUDIODRIVER=dummy` in GemRB's env (`tools/harness.py` `run()`). SDL's dummy device discards the output, so nothing is audible; OpenAL is not picked (the cfg names SDLAudio). Default stays `-q`. Documented in [Scenario format](/testing/scenario-format.md).
- `music_sound` uses it and expects `MUSImporter ... Playing DM02_1\DM02_1A` (the log prints the playlist name upper case, path joined by `\`). Run took 11s, same as with `-q`; `--all` 122/122.
