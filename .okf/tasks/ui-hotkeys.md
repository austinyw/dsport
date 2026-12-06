---
type: task
title: 'UI mix: BG2 hotkeys for every window and action'
description: 'Bind BG2s default keys (inventory I, map M, journal J, record R, spells, rest, quick slots, pause space) to the new UI and list them in the options.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ui-menu-buttons.md, /tasks/ui-action-bar.md]
touches: [gemrb/GUIScripts/darksun/DSHotkeys.py, gemrb/override/keymap.2da, tests/scenarios/ui_hotkeys.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: BG2 hotkeys for every window and action

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Do
- Keys through GemRB's keymap (`keymap.2da`) or the darksun GUIScripts; one list of keys shown in the options or a help screen.
- Scenario: each window key opens its window (key steps).

## Done when
Every window and the main actions have a key, the list is shown in game, and the scenario passes.
