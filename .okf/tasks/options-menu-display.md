---
type: task
title: 'In-game options menu: display scale and fullscreen'
description: 'An Options entry in the Esc menu (and the start menu) with, first, the display settings: the logical resolution that sets the interface scale, and fullscreen on/off. Other settings join it later.'
status: draft
task_state: in-progress
priority: 4
size: M
depends_on: [/tasks/resolution-default-user-check.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, gemrb/GUIScripts/darksun/DSOptions.py, gemrb/GUIScripts/darksun/Start.py, tests/scenarios/]
verify: [options_display, pause_save_quit, pause_save_name]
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

## Result (2026-12-06)
- **Native check:** GemRB 0.9.5 reads `Width`/`Height`/`Fullscreen` only from the cfg given with `-c` (`InterfaceConfig.cpp`); the logical size cannot change while it runs. `GemRB.SaveConfig()` (what `GUIOPT.py` uses) writes the `defaults.ini` keys to `gem-<INIConfig>`, and `Full Screen` from there is read at start, but cfg `Fullscreen=1` forces fullscreen afterwards (`Interface::Init`), so it cannot store "windowed". There is no fullscreen getter, and Ctrl+F flips the `Full Screen` variable from whatever it holds.
- **Mechanism:** `DSOptions.py` rewrites the cfg GemRB started with (the harness run's `harness.cfg`, else `build/darksun-<game>.cfg` beside the game folder, `paths.Layout.cfg`): `Fullscreen` (applied at once by `GemRB.SetFullScreen`) and `Height` with `Width` = height x desktop aspect (`GetDeviceCaps` DESKTOPHORZRES/VERTRES, not `SetProcessDPIAware`, which would change GemRB's own window; clamp 1024..5120 as `tools/resolution.py`). The scale applies at the next start; the title says so. `Start.OnLoad` calls `DSOptions.Sync()` so `Full Screen` matches the cfg before any Ctrl+F.
- **UI:** the Esc menu is now Resume / Save game / Options / Quit (the CHU's three buttons moved up a row, a fourth BTNHOR button made like them). Options: Back / MODE: FULL|WINDOW / SCALE: <height>, the label "Display / Smaller scale, bigger interface" (or "Scale N at next start").
- **Scenario** `options_display`: Esc, Options, the Mode button to fullscreen (cfg `Fullscreen=1`, variable 1), back via the handler (clicks cannot reach a fullscreen window), the Scale button (cfg Height = next of `Heights()`, Width = `WidthFor`), Back, Resume. Run alone: PASS (20 s; shots options, options_full, scaled, main).
- **Not done here:** the start menu (its buttons are lettering art; [options-menu-start-screen](/tasks/options-menu-start-screen.md)) and a DS1-styled panel with rows for the other settings ([options-menu-ds-panel](/tasks/options-menu-ds-panel.md)). The play cfg is regenerated by `build_game.py`/`install.py`, which resets the choice; for players `install.py` runs once.
- **Suites on 86680ca5:** DS1 `harness.py --all` 144/144 (options_display, pause_save_quit, pause_save_name pass). DS2 `--all --ds2` 22/23: `ds2_death_give` timed out (282 s, also on its rerun), the D2RG44 trip timeout in pitfalls; main's baseline at the fork point (2ea54733) failed it too.
