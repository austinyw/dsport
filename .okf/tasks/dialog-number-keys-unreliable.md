---
type: task
title: 'Conversations: number keys 1, 2, 3 sometimes do nothing'
description: 'Choosing a reply with the number keys works only some of the time in conversations.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py, gemrb/GUIScripts/darksun/DSHotkeys.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T05:00:00Z
---

# Conversations: number keys 1, 2, 3 sometimes do nothing

**User report (2026-12-19):** "sometimes num presses (1,2,3) don't work in conversation. sometimes they do". Game not named: check both.

## Do
- Find which window has the keyboard during a conversation and who handles digit keys: GemRB's own dialog option hotkeys, `DSDialogUI.py`, and `DSHotkeys.py` (which may take digits for party selection or other hotkeys). Candidates: focus left on another window or control (after a click, a portrait, the message window), the reply list not ready when the key arrives, top-row vs keypad digits, or a hotkey binding that wins when the game window has focus.
- Reproduce in a scenario that sends digit key events (top row and keypad) at several points of a conversation (first node, after a click elsewhere, after a reply).

## Done when
- The cause is named; digits 1-9 choose the matching reply every time in the scenario, top-row and keypad, both games.
