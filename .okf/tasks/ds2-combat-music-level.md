---
type: task
title: 'DS2 music: pick the combat bucket by COMBAT_MUSIC_LEVEL'
description: 'DS2 scripts set the combat music intensity with request 52 (COMBAT_MUSIC_LEVEL); the port plays ds2b2 in every fight. Make a high or low level switch the battle playlist to ds2b3 / ds2b1.'
status: draft
task_state: open
priority: 6
size: S
parent: ds2-music-area-wiring
touches: [tools/translate/actions.py, tests/scenarios]
tags: [audio, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# DS2 music: pick the combat bucket by COMBAT_MUSIC_LEVEL

## Goal
A DS2 fight plays the combat bucket DS2 would: intensity < 4 -> `ds2b1`, 4-7 -> `ds2b2`, > 8 -> `ds2b3` ([DS2 CD audio tracks](/engine/ds2-cd-audio.md)).

## Context
- [ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md) gives every DS2 ARE one battle slot, `ds2b2` (GemRB has one per area).
- Request 52 (0x3DA, [DS2 request codes](/reference/ds2-request-codes.md)) sets byte `[14E7]`, the intensity the DJ picker gets in combat mode. The translator could map it to a variable that a battle-start hook (or `SetMusic(SONG_BATTLE, <row>)`) turns into the matching `songlist.2da` row.
- Justification: the high bucket (tracks 02, 04, 06) is DS2's boss music; without this, boss fights sound like any skirmish.

## Done when
A DS2 scenario that runs a script with request 52 at a high level and then fights logs `MUSImporter ... Loading ds2b3.mus`.
