---
type: task
title: "Second speaker's name in a dialog"
description: "Show the name of the character whose face the dialog panel shows, not always the dialog owner's, when a second character answers."
status: draft
task_state: in-progress
parent: dialog-portrait-switch
priority: 5
size: M
depends_on: []
touches: [tools/translate/dlgportraits.py, tools/plain/dsrc.py, tools/build_game.py, tools/gen_ids.py, gemrb/override/action.ids, gemrb/override/instant.ids]
verify: [dialog_second_speaker_name, dialog_portrait_switch, dialog_portrait_restore, script_dialog_portrait]
tags: [dialog, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Second speaker's name in a dialog

## Goal
Since [Dialog portrait switching](/tasks/dialog-portrait-switch.md) a page shows the face DS shows, but GemRB still prints the dialog owner's name before the text: the Blind One's line in Tanelyv's dialog (G1610001 s91) reads "Tanelyv - I have dreamt of you", next to the Blind One's face. DS prints no name at all, so a wrong one is worse than none.

## Approach
- A page whose portrait is not the owner's own (`dlgportraits._flow` knows both) needs another name, or none. `DisplayStringName` prints the text alone when the name is empty.
- Try action 288 `SetName(I:STRREF*)` (in our action.ids; not tried yet) as an instant action, used as the portrait change is, and set back at the end of the dialog. Check that it works on a released GemRB.
- If there is none, look at wrapping the text area from `DSDialogUI`.
- PORT id to name: a table only where one creature owns the id; otherwise no name.

## Done when
A scenario shot of G1610001 s91 does not name Tanelyv, and s92 does again; all scenarios pass.

## Depends on
- Nothing.
