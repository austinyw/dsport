---
type: task
title: 'Jog is no longer the default move mode'
description: 'The game starts in walk mode; jog was made the default by walk-jog-toggle and should be again.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/, gemrb/override/]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# Jog is no longer the default move mode

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"the default should be jog instead of walk."

**Background:** [walk-jog-toggle](/tasks/walk-jog-toggle.md) (done 2026-12-01) set jog as the default (the "Always Run" var), and [walk-jog-button](/tasks/walk-jog-button.md) shows WALK/JOG on a slot box (`DSMenuButtons.py` `RUN_TEXT`). A new game in DS2 now starts in walk: find what resets it (a cfg default the installer writes, a new-game or load path, or DS2-only setup).

## Do
- Fix it at the source, and extend the `walk_jog_toggle` scenario (or a new one) to check the mode right after a new game and after loading a save, in both games.

## Done when
- Both games start a new game and load a save in jog; the scenario checks it and passes.
