---
type: task
title: 'In-game options menu: display scale and fullscreen'
description: 'An Options entry in the Esc menu (and the start menu) with, first, the display settings: the logical resolution that sets the interface scale, and fullscreen on/off. Other settings join it later.'
status: draft
task_state: in-progress
priority: 4
size: M
depends_on: [/tasks/resolution-default-user-check.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, gemrb/GUIScripts/darksun/DSOptions.py, tests/scenarios/]
tags: [ui, options, display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# In-game options menu: display scale and fullscreen

**Opened (user, 2026-12-03):** "there should be an options menu in-game that, among other things, changes the scaling resolution and fullscreen toggle."

## Context
- The Esc menu ([esc-pause-menu](/tasks/esc-pause-menu.md), `DSPauseMenu.py`) offers Resume / Save game / Quit; the start menu has no options either. Fullscreen switching works ([fullscreen-toggle](/tasks/fullscreen-toggle.md), Ctrl+F).
- GemRB has no GUI-only scale: the logical `Width`/`Height` in the cfg decides how big the interface looks, and SDL stretches it in fullscreen ([resolution-default-user-check](/tasks/resolution-default-user-check.md), `tools/resolution.py`; the default becomes height 1080 at the desktop aspect, fullscreen).
- Native first: check what GemRB's own option screens do (BG2/IWD `GUIOPT.py` graphics options, `GemRB.SetFullScreen`/the fullscreen game variable, how a changed resolution is stored: `gem.ini`/`baldur.ini`-style keys or the cfg) in [GemRB reference](/reference/gemrb-reference.md) and the shipped source before writing a mechanism. GemRB 0.9.5 may not change the logical resolution while running: then the menu saves the choice and says it applies at the next start.
- Other settings that will want a place here: difficulty ([difficulty-settings](/tasks/difficulty-settings.md) already plans `GUIOPT.py`), sound volumes, walk/jog ([walk-jog-button](/tasks/walk-jog-button.md)). Build the menu so they can be added as rows.

- DS1's own options panel (icons, sound and music sliders, GAME DIFFICULTY): captures 020 and 021 in [DS1 screen captures](/reference/ds1-captures.md). Follow its layout and art where it fits.

## Do
- An Options entry in the Esc menu (and on the start menu if GemRB's start screen allows it) opening a Dark Sun-styled window.
- Display: interface scale as a short list of heights at the desktop aspect (720, 768, 900, 1080, 1440, capped at the desktop height; the label says smaller height = bigger interface) and a fullscreen toggle. Persist both so the next start uses them.
- A scenario opens the menu, toggles fullscreen off and on, picks another height, and checks the stored values (and the live window where GemRB applies it at once).

## Done when
From the Esc menu the player can switch fullscreen and pick the interface scale, the choice survives a restart, and the scenario passes with all others.
