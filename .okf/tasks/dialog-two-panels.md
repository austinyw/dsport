---
type: task
title: 'Dialog: two panels and WHAT DO YOU SAY? header'
description: 'Decide whether to imitate the DS split dialog (speaker panel on top, WHAT DO YOU SAY? and the replies at the bottom), which stock GemRB cannot do.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py]
tags: [dialog, ui, decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog: two panels and WHAT DO YOU SAY? header

## Goal
DS shows the speaker's portrait and words in a panel at the top of the screen, and "WHAT DO YOU SAY?" (yellow) with the replies at the bottom. GemRB's DialogHandler writes the portrait, the words and the replies into one TextArea (`MsgSys`), so the port shows one panel ([Dialog continue window](/engine/dialog-continue-window.md)).

**Result (user decision, 2026-12-01): option 1, live with one panel.** No script workaround, no engine patch, no follow-up task.

## Question for the user
1. Live with one panel (current).
2. Script workaround: a second window at the top that copies the current speaker text out of the TextArea on each page. Fragile: GUIScript has no "dialog text shown" hook, and the text would still be in the bottom panel too.
3. Engine patch: DialogHandler writes the state text and the replies to two TextAreas and prints a header. This means shipping a patched GemRB; so far the port runs on stock GemRB.

## Done when
The user has chosen; a follow-up task exists for 2 or 3.

## Depends on
- Nothing.
