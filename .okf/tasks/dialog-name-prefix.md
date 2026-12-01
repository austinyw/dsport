---
type: task
title: 'Dialog: speaker name prefix and reply numbers'
description: 'Decide about GemRB printing "Name - " before the speaker text and "1. - " before replies; DS shows neither.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py]
tags: [dialog, ui, decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog: speaker name prefix and reply numbers

## Goal
GemRB prints the speaker's name before each line ("Cragg - We have ...", `DisplayFormatName`, in the actor's major colour) and numbers the replies ("1. - "). Both are hardcoded in the engine; DS shows neither ([Dialog continue window](/engine/dialog-continue-window.md)).

**Result (user decision, 2026-12-01): option 1, keep both.** No engine patch, no follow-up task.

## Question for the user
1. Keep both (current). The name helps in the scroll-back history the port keeps (decision 2026-11-27).
2. Engine patch: make the formats configurable and drop the name and/or the numbers. There is no data-only way: the speaker's name is also its tooltip and journal name.

## Done when
The user has chosen; a follow-up task exists if a change is wanted.

## Depends on
- Nothing.
