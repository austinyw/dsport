---
type: task
title: 'UI mix: BG2-style action bar in DS art'
description: 'The bottom action bar (attack, guard, talk, quick weapons, quick spells and psionics, special abilities) in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: the action bar right of the message log in the bottom panel, see [UI mix](/ideas/ui-mix.md) "Layout mockups".'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSActionBar.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios/ui_action_bar.json]
tags: [ui]
verify: [ui_action_bar]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: BG2-style action bar in DS art

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The bottom action bar (attack, guard, talk, quick weapons, quick spells and psionics, special abilities) in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: the action bar right of the message log in the bottom panel, see [UI mix](/ideas/ui-mix.md) "Layout mockups".

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Buttons per the chosen layout; quick slots follow the selected PC.
- Scenario: the attack button then a click on a hostile creature starts an attack (game-set check).

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

**Result (2026-12-10):** done. `DSActionBar.py`: mockup A's 2 x 5 bar of DS ICONs (talk, melee, missile, guard, abilities chooser; quick spells 1-3, stop, pause) as controls 100-109 at the right end of MSGWIN, which `DSDialogUI` makes 190 px high in the `DSUIMix.Frame` stone (hidden in dialogs). Scenario `ui_action_bar` (PASS): layout, quick spell 1 follows the selected PC, chooser opens and closes by real presses, melee press + click on the hostile drummer makes Player1 (Torvak) attack it, dialog layout hides the bar. Fix found on the way: closing the chooser inside the press handler left the next attack click doing nothing (2 of 2 FAIL; close from a `py` step PASS); it now closes on a 1 ms timer (pitfalls.md). Follow-ups: [ds1-quick-weapon-slots](/tasks/ds1-quick-weapon-slots.md), [psionic-power-icons](/tasks/psionic-power-icons.md).
