---
type: task
title: 'Dialog speaker portraits from DS'
description: 'Show the portrait DS dialogs set (GPL print command 1, PORTRAIT) on the speaking creature, so the dialog panel shows it the GemRB way.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/, tools/actors.py, tools/build_game.py, tests/scenarios/big_dialog.json]
tags: [dialog, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog speaker portraits from DS

## Goal
User (2026-11-27): every speaker should have a portrait in the dialog window. Today none does: the translator ignores DS's PORTRAIT command, so GemRB's `TextArea::SetSpeakerPicture` (drawn at the dialog text's top left from the speaker's portrait) gets nothing.

Result (2026-11-27): the PORTRAIT command is GPL `SHOW_PIC id` (id = PORT chunk). DialogBuilder records the ids a talk dialog reaches; build_game gives each speaker's CRE the id its dialogs show most (`D1PnnnL`, small and large portrait fields): 159 of 169 speakers. Shot: `big_dialog` (Cragg, D1P120). Placed speakers with none: only the Serf (D1C00066, G0600001, D1RG26); 32 speakers' dialogs show several ids, switching moves to [Dialog portrait switching](/tasks/dialog-portrait-switch.md).

## Context
- [Dialog continue window](/engine/dialog-continue-window.md) (Dark Sun look, what GemRB draws).
- [DS portraits](/tasks/ds-portraits.md): D1Pnnn/D2Pnnn{L,M,S}.bmp, nnn = PORT id.
- opends `docs/reference/screen-flow.md` §6: dialog print command 1 = PORTRAIT (`push word [bp+0xC]; call GetPortrait`).

## Approach
- Find where GPL dialogs issue the PORTRAIT command and with which PORT id; give the speaker's CRE that portrait (small/medium portrait fields), or switch it per dialog if one creature uses several.
- List the speakers with no PORTRAIT anywhere: that list feeds [Dialog portrait gaps](/tasks/dialog-portrait-gaps.md).

## Done when
A scenario shot of a talk with a speaker DS gives a portrait shows the portrait in the dialog panel; all scenarios pass.

## Depends on
- Nothing.
