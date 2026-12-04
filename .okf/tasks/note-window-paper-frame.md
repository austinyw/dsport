---
type: task
title: 'Notes and item pop-ups on the paper frame'
description: 'Show readable items (scrolls, letters, decrees) and item descriptions on the DS2 torn-parchment sheet, and look for other text windows it suits (journal, text screens).'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ui-ds2-frame-art.md]
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ui, art]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# Notes and item pop-ups on the paper frame

**Opened (agent, 2026-12-04):** follow-up of [ds2-captures-2026-12-04](/tasks/ds2-captures-2026-12-04.md).

## Goal
User (2026-12-04) likes DS2's paper frame for notes (captures 019 item pop-up and 020 note text in [DS2 screen captures](/reference/ds2-captures.md): cream parchment, torn and burnt edges, dark red text). Use it in the port where it fits, in both games.

## Do
- Find how the port shows a note's text today (DS1 decree scroll, DS2 scroll from Matthias: which GPL statement, which GemRB window) and how an item's description is shown.
- Put the note text on the paper sheet from [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md), with a text colour that reads on it.
- Then the item description / pop-up, if GemRB's item info window can take the art.
- List other windows it would suit (journal, chapter/text screens, the inventory figure's background as in DS2) and file a task for each one worth doing.

## Done when
A scenario reads a note and its shot shows the text on the paper sheet; all scenarios pass; candidates for further use are filed.

## Depends on
- [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md)
