---
type: task
title: 'DS2: after the intro and loading the character, the intro music plays instead of the game-start music'
description: 'Once the intro is over and the character is loaded, DS2 plays the intro cinematic music instead of the music the game starts with.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/ds2music.py, tools/build_ds2.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# DS2: after the intro and loading the character, the intro music plays instead of the game-start music

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"after all the cinematics, after loading the character, it plays the intro cinematic music instead of the game start music."

## Do
- Find what sets the music when the first area loads (its ARE music fields from `ds2music.py`, a music action in the start script, or the intro's music left playing) and what the original plays there (CD track and DOSBox capture).
- May share a cause with [ds2-new-game-movies-only-intro](/tasks/ds2-new-game-movies-only-intro.md); do that first if so.

## Done when
- A harness scenario starting a new game checks the music playing once control is given to the player; it names the original's track. DS1 checked.
