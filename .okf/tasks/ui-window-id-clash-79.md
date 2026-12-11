---
type: task
title: 'UI: DSRecord and DSActionBar both use window ID 79'
description: 'DSRecord.WIN_ID and DSActionBar.ABIL_ID are both 79; opening one while the other is up may fail to register ("Unable to register window 79"). Give one an unused ID and keep a list of the DS window IDs.'
status: draft
task_state: done
verify: [ui_window_ids, ui_hotkeys, ui_record_window, ui_menu_buttons, ui_action_bar, ui_spellbook_windows]
parent: ui-menu-buttons
priority: 4
size: S
touches: [gemrb/GUIScripts/darksun/DSRecord.py, gemrb/GUIScripts/darksun/DSActionBar.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T20:00:00Z
---

# UI: DSRecord and DSActionBar both use window ID 79

## Context
Found while fixing [ui-menu-buttons](/tasks/ui-menu-buttons.md) verifier fail 1, which was the same kind of clash (the menu column and `ui_mix_art`'s test window both used 77; the column now uses 80). `DSRecord.py` has `WIN_ID = 79` and `DSActionBar.py` has `ABIL_ID = 79` (the psionics/abilities chooser, alias DSABIL). Untested whether both can be open at once.

## Do
- Scenario first: open the psionics chooser, then the character record (real presses), and check both windows exist.
- If it fails, move one to an unused ID (81+), and note the DS window IDs in one place (a comment or a small table in DSUIMix).

## Result
It failed as feared, and the clash was wider: DSRecord, DSSpellbook and DSABIL all used 79, and DSKEYS (81) shared its ID with PORTTAB. Before the fix, scenario `ui_window_ids` failed at step 5: the record press with the chooser up raised in `DSRecord.Open` and no `WIN_REC` opened (run 20261211-031223). Now every runtime DS window takes its ID from `DSUIMix.WINDOW_IDS` (78 PORTWIN, 79 WIN_REC, 80 DSMENU, 81 PORTTAB, 82 DSABIL, 83 WIN_SPELLBOOK, 84 DSKEYS), and the scenario passes 4/4 (chooser + record open together, spellbook, K list beside PORTTAB, no "Unable to register window 78-84", IDs distinct). Also fixed: `DSHotkeys.ShowList` returned its window to the keymap callback, which logged "Unhandled return type" on every K press.

## Justification
A clash shows up only as a RuntimeError when both windows meet, which players can hit by opening the record with the chooser up.
