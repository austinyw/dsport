---
type: task
title: 'UI mix: spellbook windows for preservers and priests in DS art'
description: 'The wizard and priest spellbook windows (memorise, cast) restyled to DS art, working for DS classes (preserver, cleric, druid, ranger).'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSSpellbook.py, tests/scenarios/ui_spellbook_windows.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: spellbook windows for preservers and priests in DS art

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The wizard and priest spellbook windows (memorise, cast) restyled to DS art, working for DS classes (preserver, cleric, druid, ranger).

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Memorise and unmemorise through the real buttons.
- Scenario: a preserver memorises a spell and rests; the spell is then castable.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.
