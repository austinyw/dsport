---
type: task
title: 'Abilities chooser: a posted mouse click on its buttons runs nothing'
description: 'In thief_stealth_backstab a harness mouse press on DSABIL control 10 (the Stealth slot) never called its OnPress, while the F12 hotkey path did. Check whether a real click on any chooser button (innates too) is lost, and fix the chooser or the harness.'
status: draft
task_state: proposed
parent: thief-stealth-mode
priority: 4
size: S
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ui, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:00:00Z
---

# Abilities chooser: a posted mouse click on its buttons runs nothing

## Found (thief-stealth-mode, 2026-12-11)
- `{"press": ["DSABIL", 10]}` (default mouse path) posted a click at the chooser button's centre (events.jsonl: `"at": "DSABIL/10"`, window `[1090, 414, 190, 116]`), and `DSActionBar.Stealth` never ran (its log line missing, modal state stayed 0). The same step with `"mouse": false` ran it every time.
- The chooser (`DSActionBar.Abilities`) is a separate window created above MSGWIN from inside the bar button's press. `ui_action_bar` never clicks a chooser button by mouse (it casts through `py`), so the innate buttons may be affected too.

## Do
- Reproduce with a mouse press on an innate button of the chooser; check `run.log` for the press and GemRB's focus window (gemrb-facts "Which window gets a key press").
- If a real click is lost, fix the chooser (focus, window order, event proxy); if only the harness click is lost, fix the harness and switch `thief_stealth_backstab` back to the mouse path.

## Done when
A mouse press on a chooser button runs it, proven by a scenario using the mouse path.
