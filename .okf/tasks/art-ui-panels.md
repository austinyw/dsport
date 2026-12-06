---
type: task
title: 'Art: DS-style art for the new UI windows'
description: 'Cut and assemble the DS1 frame and button art the UI mix windows need (portrait column, action bar, menu buttons, record, spellbook, map, journal) so they share one look.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/ui-mix-layout-choice.md]
touches: [tools/uimixui.py, tools/build_game.py, gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun/DSUIMix.py, gemrb/override]
tags: [art, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Art: DS-style art for the new UI windows

**Opened (user, 2026-12-05):** split from the epic [phase-6-art](/tasks/phase-6-art.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it).

## Do
- One Stage A art module that builds the frames and buttons the chosen layout needs from RESOURCE.GFF pieces (as `storeui.art` does), with a shot of each piece.
- Set up the shared hooks once, so each UI-mix task adds only its own files (narrowed touches, 2026-12-06): `build_game.extract` calls `uimixui.art` (the one art module), and `Game.py` installs `DSUIMix.py`, which imports each `DS*.py` UI module present (`DSPortraitColumn`, `DSMenuButtons`, `DSActionBar`, `DSJournal`, `DSMapWindow`, `DSRecord`, `DSSpellbook`) and calls its `Install()`. The UI-mix tasks depend on this task and must not need to edit `build_game.py` or `Game.py`.

## Done when
The UI tasks can use the art by name, and a contact sheet of every piece is recorded.
