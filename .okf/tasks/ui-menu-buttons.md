---
type: task
title: 'UI mix: menu buttons for map, journal, inventory, record, spells, options, rest'
description: 'The menu button column (or bar) that opens every game window, in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: a menu button column on the left, see [UI mix](/ideas/ui-mix.md) "Layout mockups".'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSMenuButtons.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios/ui_menu_buttons.json]
tags: [ui]
verify: [ui_menu_buttons]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: menu buttons for map, journal, inventory, record, spells, options, rest

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The menu button column (or bar) that opens every game window, in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: a menu button column on the left, see [UI mix](/ideas/ui-mix.md) "Layout mockups".

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- One button per window: area map, journal, inventory, character record, spellbook, psionics, options, rest.
- Scenario: each button opens its window (press steps, window checks).

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

## Result (2026-12-10)
**Result:** done. `gemrb/GUIScripts/darksun/DSMenuButtons.py` (run by `DSUIMix.Install`): a DS stone column (alias `DSMENU`) at the left edge above the 230 px bottom panel, 120 px with one button per row where 8 rows fit (1080 px screens), else two per row (190x490 on the harness's 1280x720). Buttons: map 10105, journal 11105, inventory 11102, record 10100, spells 11103, psionics 11104 (the action bar's psionics/abilities chooser), options 10103 (the game menu), rest (slot box 11100 + REST: DS1 has no rest ICON, checked against every 10000-15109 ICON). Journal and spells are disabled until DSJournal / DSSpellbook exist (a handler is looked up at press time, so those tasks need only a `Toggle()`). Scenario `ui_menu_buttons` PASS 7/7 (45 s): real presses open and close the map, inventory, record and psionics chooser, open the game menu (closed by Resume), open the map again after it, and REST in the arena is refused with the fire-ring message and no time passes; shots `ui_menu_buttons` and `ui_menu_buttons_rest`.

Found on the way: the stock `GUICommonWindows.RestPress` crashes the game (`RunRestScripts` asserts on BG2's missing `pdialog.2da`), so the button calls `GemRB.RestParty(15, -1, 0)` itself (gemrb-facts.md); a hollow slot-box sprite misses clicks (`Button::HitTest`), so the box is an event-ignoring button under the clickable one; a press must focus an open WIN_TOP first or `CreateTopWinLoader` refuses to close or replace it. `DSDialogUI.py` needed no change. Proposed: [ui-action-bar-ds2-hollow-buttons](/tasks/ui-action-bar-ds2-hollow-buttons.md), [ui-log-demo-buttons](/tasks/ui-log-demo-buttons.md).
