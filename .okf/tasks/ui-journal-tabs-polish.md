---
type: task
title: 'UI mix: journal tabs that show the open section, and a scrollbar'
description: 'The journal tabs (BTNHOR) do not mark the open section and overhang to the left; the entry list has no scrollbar.'
status: draft
task_state: in-progress
parent: ui-journal-window
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSJournal.py, tests/scenarios/ui_journal_window.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:10:00Z
---

# UI mix: journal tabs that show the open section, and a scrollbar

## Goal
The journal (task [ui-journal-window](/tasks/ui-journal-window.md)) marks which tab is open and shows a scrollbar for a long list.

## Why
Shot `ui_journal_window`: BTNHOR's pressed frame looks like its up frame, so the open tab (Quests, Done quests, Journal, Notes) cannot be told apart, and its left curl hangs past each tab. With many entries the list scrolls only by the mouse wheel; nothing shows there is more.

## Do
- Mark the open tab: a selected sprite from the DS art (an ICON-style frame, or a gold label colour / rim as the portrait column's selection rim), or a cut of the button without the curl (`tools/uimixui.py`).
- Add a scrollbar to the text area from DS art, if a DS scroll piece exists (see `tools/storeui.py`).
- Scenario `ui_journal_window`: check the open tab's state after each press.

## Done when
A shot shows which tab is open and a scrollbar with a long list; all scenarios pass.
