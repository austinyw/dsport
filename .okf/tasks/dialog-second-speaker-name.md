---
type: task
title: "Second speaker's name in a dialog"
description: "Show the name of the character whose face the dialog panel shows, not always the dialog owner's, when a second character answers."
status: draft
task_state: done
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

## Result
Done (2026-12-18). A portrait change to a face that is not the owner's own now also runs `SetName(@id)` and `SetRegularNameStrRef(Myself,@id)` (GemRB prints the short name on a first talk and the long one after, `Actor::GetDefaultName`; action 288 sets the long one, the new id 415 the short one; both added to `instant.ids`, so they run before the next page shows, as the portrait does). The name is that face's one speaker's CRE name (`dlgportraits.face_names`), else " " (trimmed: no "Name - "). Going back to the owner's face, and the end of a talk dialog, sets the owner's CRE name back; a speaker whose name is not known keeps it. The 0.9.5 ship source has both actions (`GameScript.cpp:1001`, `:1012`); facts in gemrb-facts.md (Dialogs). The approach's first idea worked, so no DSDialogUI wrapping.
- What the player notices: in Tanelyv's dialog with the blind one (G1610001), the line "I have dreamt of you" now reads "Blind One - ..." beside the Blind One's face instead of "Tanelyv - ...", and Tanelyv's next line is named Tanelyv again. Scenario `dialog_second_speaker_name` checks the printed name on s91, s92, s93 (`GetPlayerName(id, -1)`, the name `DisplayStringName` uses) and shoots the pages; `--prove`: main FAILs at s92 ("prints 'Tanelyv'"), this build PASSes.
- Suites: DS1 290/290; DS2 92/93 under -j4, the one FAIL `ds2_allegiance` (Prosser 62 NEUTRAL, an area-script allegiance check, no dialog) passed 10/10 on its own rerun. Builds: DS1 2781 portrait changes in 80 dialogs, DS2 10946 in 179.
- Limit: a dialog left without an end transition keeps the last face and name (as before for the face).
