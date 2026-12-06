---
type: task
title: 'Options on the start menu'
description: 'The display options (fullscreen, interface scale) reachable from the start menu too, not only from the Esc menu in a game.'
status: draft
task_state: proposed
parent: options-menu-display
priority: 4
size: S
depends_on: [/tasks/options-menu-display.md]
touches: [gemrb/GUIScripts/darksun/Start.py, tools/startui.py]
tags: [ui, options, display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Options on the start menu

Follow-up of [options-menu-display](/tasks/options-menu-display.md), which put Options into the Esc menu only (`DSPauseMenu.ShowOptions`, settings logic in `DSOptions.py`).

## Context
- The start menu (`Start.py`, `start.chu` window 0) has four stone buttons carrying DS1's own lettering as art (made by `tools/startui.py`), not text. An Options entry there needs a fifth button with matching lettering (or a text button that fits the style) and room on the title card.
- `DSOptions` holds the logic (cfg path, fullscreen, heights); a start-menu view can reuse it as the Esc menu's Options view does.

## Do
- An OPTIONS button on the start menu opening the same display settings (fullscreen, scale).
- Extend `options_display` or add a menu scenario (`menu_steps`) that presses it.

## Done when
The start menu offers Options, its settings are stored as from the Esc menu, and the scenario passes with all others.
