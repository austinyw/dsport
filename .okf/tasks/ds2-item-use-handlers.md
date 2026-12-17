---
type: task
title: 'DS2: run the USE handlers of carried items'
description: 'DS2 registers about 60 USE handlers on carried items (MAS 99 and others: poison mushroom, gas vial, whistle, spray bottle, the dragon book behind a CALL_LOCAL); the port runs none of them, and only the plain BOOK notes are shown (DSNote).'
status: draft
task_state: open
parent: note-window-paper-frame
priority: 5
size: L
touches: [tools/translate/bafbuild.py, tools/translate/actions.py, tools/notes.py, gemrb/GUIScripts/darksun/DSItemInfo.py, gemrb/GUIScripts/darksun/DSNote.py, tests/scenarios]
tags: [translation, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md).

## Goal
Using a carried item in DS2 runs its USE handler (`CREATE_USE_TRIGGER(addr, chunk, name(-oid))`, oid >= 30000; about 62 registrations, most in MAS 99). GemRB runs no script when an inventory item is used, so none of them runs in the port. note-window-paper-frame shows only the literal BOOK pages (11 items, `tools/notes.py`, `dsnotes.2da`, Read in the item info window).

## Do
- List the handlers by kind: narration only (30062 orders scroll, 30068 papers), BOOK pages behind a CALL_LOCAL / COMPARE / EXIT_GPL (30032, 30035/30036/30044 the dragon book, 30050, 30065), MENU books (30038, 30039, Solurnis' spellbook), effects (30029 poison mushroom PHYS_DAMAGE, 30055 gas vial, 30056 whistle, 30053 sprayer, 30049 rock at Tantris, 30041 teleport).
- Pick a GemRB path for "use": e.g. the item info window's Read/Use button setting a global that an area or baldur script runs the translated handler on, or an ITM ability casting a SPL that sets it.
- Show the narration lines (message log or the note sheet) and the remaining BOOK pages.

## Justification
Several are quest steps (the vial, the rock, the whistle, the dragon book); today using them does nothing.
