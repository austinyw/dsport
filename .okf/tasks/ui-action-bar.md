---
type: task
title: 'UI mix: BG2-style action bar in DS art'
description: 'The bottom action bar (attack, guard, talk, quick weapons, quick spells and psionics, special abilities) in the chosen layout and DS art. Layout (user, 2026-12-06): mockup A, BG2 columns: the action bar right of the message log in the bottom panel, see [UI mix](/ideas/ui-mix.md) "Layout mockups".'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSActionBar.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios/ui_action_bar.json]
tags: [ui]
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
