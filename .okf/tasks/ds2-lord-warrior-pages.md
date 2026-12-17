---
type: task
title: 'DS2: show the Lord Warrior text pages where the game does'
description: 'RESOURCE.GFF BMP 11101-11138 are 122x154 pages of the Lord Warrior''s monologues, shown mid-game. cinematics.ds2 writes them as D2T<n>/D2U<n> (PAL 1000 assumed); find their trigger and palette and show them.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/ds2-intro-cinematic.md]
touches: [tools/cinematics.py, tools/translate/actions.py, gemrb/GUIScripts/darksun/TextScreen.py]
tags: [ds2, cinematics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: show the Lord Warrior text pages where the game does

**Opened (agent, 2026-12-03):** found in [ds2-intro-cinematic](/tasks/ds2-intro-cinematic.md).

## Context
- BMP 11101-11138 are not intro captions (the intro's captions are drawn into the stills): they are the Lord Warrior's (and Dregoth's?) mid-game monologues ("I see the Lord Warrior is progressing well with my sanctuary...", "How is it that they have ventured to this place!..."). Several are stored upside down (most of the rows on a contact sheet were).
- `cinematics.ds2` writes them as `D2T<n>` (3x) / `D2U<n>` (2x) with PAL 1000, unflipped; the palette is a guess (it gave blue-grey letters with PAL 11150).
- BMP 11015/11016 (unchecked) may be the frame they are shown in, beside a portrait.

## Do
- Find what shows them: a GPL `REQUEST` (as DS1's REQUEST 6 cinematics) or the EXE; which page at which point, and their palette.
- Flip the upside-down ones (`cinematics.DS2_FLIPPED`), translate the trigger to `TextScreen(...)` (a one-row 2DA per page, or a PICTURES-style entry), and add a scenario.

## Done when
A DS2 scenario reaches one of these points and the page shows upright, in its own colours, with no errors in GemRB.log.
