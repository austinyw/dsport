---
type: task
title: 'UI: DSRecord and DSActionBar both use window ID 79'
description: 'DSRecord.WIN_ID and DSActionBar.ABIL_ID are both 79; opening one while the other is up may fail to register ("Unable to register window 79"). Give one an unused ID and keep a list of the DS window IDs.'
status: draft
task_state: proposed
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

## Justification
A clash shows up only as a RuntimeError when both windows meet, which players can hit by opening the record with the chooser up.
