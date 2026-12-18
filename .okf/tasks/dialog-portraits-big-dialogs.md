---
type: task
title: 'Portrait switching in big dialogs'
description: 'Give the dialogs that are too big with portrait actions their SHOW_PIC portrait changes without losing other precision (22 DS1, 128 DS2 dialogs show one face throughout).'
status: draft
task_state: proposed
parent: dialog-portrait-switch
priority: 5
size: M
depends_on: [/tasks/dialog-portrait-switch.md]
touches: [tools/translate/dlgbuild.py, tools/translate/driver.py, tools/translate/dlgportraits.py]
tags: [dialog, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Portrait switching in big dialogs

## Goal
[Dialog portrait switching](/tasks/dialog-portrait-switch.md) adds a portrait action on the way to each page whose `SHOW_PIC` id differs. In big dialogs those actions stop states and paths from merging, so the dialog goes over the size budget. To keep main's precision (DS2 G0530001 lost nine random switches and its .d dropped from 5.6 MB to 1.1 MB), `driver.build_tries()` first rebuilds a too-big dialog without portrait actions. Those dialogs show the speaker's own face on every page. The build prints them on the line "dialogs too big with portrait actions, built without them": 22 in DS1 (G0120064, G0270001, G1680001, ...), 128 in DS2 (G0460001, G0530001, G1630286, many S04xxxxx script dialogs).

## Approach
- Measure which part grows: the merge keys (pending actions in the state key) or the action text itself.
- Keep the portrait id out of the merge key and merge states that differ only in it where the next page's id is the same, or set the portrait at the target state's entry (one action per state, not per path).
- Count how many of the 150 dialogs then build with their actions, and check `todo_summary.py` stays at ds1 951 and ds2 3520 or lower.

## Done when
A scenario shows a second face in one of the listed dialogs (e.g. G0530001 if it has a second id), and the build's list is shorter with no todo total rising.
