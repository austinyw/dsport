---
type: task
title: 'Art: DS-style art for the new UI windows'
description: 'Cut and assemble the DS1 frame and button art the UI mix windows need (portrait column, action bar, menu buttons, record, spellbook, map, journal) so they share one look.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/ui-mix-layout-choice.md]
touches: [tools/uimixui.py, tools/build_game.py, tools/build_ds2.py, gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun/DSUIMix.py, tests/scenarios/ui_mix_art.json, .okf/ideas/ui-mix.md, .okf/engine/gemrb-facts.md]
verify: [ui_mix_art]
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

## Result (2026-12-07)
- **Art** `tools/uimixui.py` (`art`, called in Stage A by `build_game.extract` and `build_ds2.extract`): the stone panel cut from one nine-slice of dialogui's panel at 3x into window backgrounds `DSUS0`-`DSUS4` (400x1600, 3840x400, 1024x768, 1600x1200, 3840x1600), the right rim `DSUSRR` (24x1600), bottom rim `DSUSRB` (3840x24) and corner `DSUSCBR`; every ICON as `DSI<id>.bam` (68x68; frames up, pressed, selected with a gold rim, disabled); the portrait frame `DSUPFRM.png` (BMP 12000 at 2x, 96x94). DS1: 301 pieces (292 icons), 0.8 s, 5.8 MB; DS2: 409 (400 icons), 0.9 s, 7.8 MB. DS2 has no ICON 6001/6003/6005/6010.
- **Hooks** `gemrb/GUIScripts/darksun/DSUIMix.py`: `Frame(win)` (background + three event-ignoring rim buttons, ids 9000-9002; refits after a resize), `Icon`, `HasIcon`, `Background`, `PORTRAIT_FRAME`, and `Install()` (runs each `UI_MODULES` module that exists), called from `Game.EnterGame`. How to use it: [UI mix](/ideas/ui-mix.md) "Shared art and hooks"; why runtime frames: [GemRB facts](/engine/gemrb-facts.md) "GUI".
- **Contact sheet:** `uimixui.py --sheet <game dir> <pieces dir> <png>`; recorded as `build/ui-mix/art-ui-panels-ds1.png` and `-ds2.png` (not committed; rebuild from any build's override).
- **Proof:** scenario `ui_mix_art` (frames a 600x300 window with the eight menu icons, checks the rim buttons' frames, refits at 800x420; shots `ui_mix_frame`, `ui_mix_frame_refit`). `--prove`: main's game FAIL (2/3 expects), this build PASS. DS1 `--all`: 153/153 (esc_menu, fullscreen_toggle, set_door passed on rerun). DS2 `--all --ds2`: 23/26; `ds2_death_give` and `ds2_journal_end` are the known D2RG44 load hangs (no done event), and `ds2_door` timed out at 60 s with every expect passed (3/3, 5/5) while 11 GemRB instances ran on the machine; alone it passed, 5/5 in 33 s. After merging main (a2ee4456) and rebuilding DS2: `--all --ds2` 26/26 (ds2_death_clone_loot, ds2_death_give, ds2_journal_end passed on rerun); DS1 rebuilt, `--all` 153/153 (use_toggle passed on rerun). Not touched by this task: no UI module installs yet, `DSUIMix.Install` only logs.
- **Limit (FYI):** DS2's stone (BMP 12003) shows a horizontal seam where its centre tile repeats, as its dialog window already does.
