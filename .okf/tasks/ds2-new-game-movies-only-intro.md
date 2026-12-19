---
type: task
title: 'DS2: a new game plays every cinematic, including the voiceless ones with subtitles, instead of only the intro'
description: 'Starting a new DS2 game plays all the cinematics, voiceless versions with subtitles among them, where only the intro should play.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/build_ds2.py, gemrb/GUIScripts/darksun/Start.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# DS2: a new game plays every cinematic, including the voiceless ones with subtitles, instead of only the intro

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"starting the game plays all the cinematics instead of just the intro. it's also doing the VOICELESS cinematics, with subtitles added."

**Background:** `build_ds2.py` prepends a block to the start area's script that shows the intro story once (`NEW_GAME_INTRO` = `DS2INTRO`, `TextScreen("D2INTRO")`, [ds2-intro-cinematic](/tasks/ds2-intro-cinematic.md)); `Start.py` `PlayIntro` plays `DSINTRO` at startup. Something chains the other cinematics after it, and picks the voiceless set.

## Do
- Find the sequence that plays at a new game (Start.py, the start area script, `D2INTRO`'s TextScreen pages, any movie list) and what the original plays at that point (DOSBox captures).
- Play only the intro, in its voiced form; the other cinematics stay for the points where the game shows them. If the voiceless + subtitled set exists for a reason (a no-speech option), keep it only behind that option.
- Check DS1's new-game sequence too.

## Done when
- A harness scenario that starts a new game records the movies and TextScreens shown, in order, and expects only the voiced intro; passes. Same for DS1.
