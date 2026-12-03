---
type: task
title: 'DS2 REQUEST 52: combat music intensity'
description: 'DS2 scripts set the combat music bucket with REQUEST 52 (DJ.DAT intensity); pick the matching ds2b<c> battle playlist for the area.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/ds2-music-area-wiring.md]
touches: [tools/translate/actions.py, tools/ds2music.py]
tags: [ds2, translator, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 REQUEST 52: combat music intensity

**Opened (agent, 2026-12-03):** from [ds2-request-codes](/tasks/ds2-request-codes.md). REQUEST 52 (`COMBAT_MUSIC_LEVEL`, [DS2 REQUEST codes](/reference/ds2-request-codes.md)) stores a in byte [14E7]; the DJ picker gets it as the intensity in combat mode: < 4 bucket 1, 4-7 bucket 2, > 8 bucket 3 (exactly 8 matches none, [DS2 CD audio](/engine/ds2-cd-audio.md)). 37 sites, a = 1-10 or a local (`lnum[7] = RAND(2) + 5` before a TELEPORT in GPL 5).

## Do
- Once areas have their battle slot ([ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md)), map REQUEST 52 to `SetMusic(<battle slot>, <ds2b<bucket> songlist row>)` in `actions.ds2_request`; a computed level picks by its RAND range or stays a TODO.
- A scenario: the area's battle song after a REQUEST 52 site.

## Done when
No `COMBAT_MUSIC_LEVEL` TODO with a constant level in the DS2 build.
