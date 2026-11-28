---
type: task
title: 'Script dialog portraits'
description: 'Script-started dialogs run on Player1, so GemRB shows the PC''s face; show the portrait DS gives them (SHOW_PIC), or none for narration.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/dialog-speaker-portraits.md]
touches: [tools/translate/bafbuild.py, tools/actors.py, tools/build_game.py]
tags: [dialog, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T23:00:00Z
---

# Script dialog portraits

## Goal
Found by [Dialog portrait gaps](/tasks/dialog-portrait-gaps.md) (2026-11-27): 968 dialogs are started by scripts (`ActionOverride(Player1,StartDialogOverride("<dlg>",Player1))`, bafbuild `DIALOG_START`), so their speaker is Player1 and GemRB's DialogHandler draws Player1's portrait. In DS, 146 of them show a portrait (SHOW_PIC) and 822 show none (narration). `work/ds1/src/todo/portraits.json` (`script`) lists each dialog's hosts and PORT ids; `tools/portrait_gaps.py` prints the counts.

Result (2026-11-28): every script dialog (890 in this build) now starts on an invisible, nameless helper owner made at Player1 (`bafbuild.narrator_dialogs`, `actors.write_narrators`): D1NAR<id> with the portrait its dialog shows most (151 dialogs, 46 ids), D1NAR000 with none for narration (739). GemRB then draws that portrait, or no face and no name, never Player1's. Owner-run `Enemy()`/`Attack()`/`RunAwayFrom()` stay on Player1 via ActionOverride (1642 actions). Engine-native: GemRB only ever shows the owner's CRE portrait and has no action to set a portrait, so a per-portrait owner is the way. Shots: `script_dialog_portrait` (`opening`, `portrait_119`). `read_orders` needed Mow's follower greeting S0502999 kept shut during setup (pre_global DSBOUT = 1): it now opens on time and the harness took it for the talk. Script dialogs that show several ids show the first one ([Dialog portrait switching](/tasks/dialog-portrait-switch.md)). Mechanism: [Dialog continue window](/engine/dialog-continue-window.md).

## Context
- [Dialog continue window](/engine/dialog-continue-window.md): the portrait is the speaker's SmallPortrait, read at every state.
- [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md) does this for talk dialogs (the speaker's CRE).

## Approach
- First check with a scenario shot what GemRB shows today for a script dialog (Player1's portrait or none).
- A dialog whose host is an actor and that shows a PORT id: start it on that actor (`StartDialogOverride` with the actor as speaker) where the dialog's actions allow, so its CRE portrait shows.
- Narration (no PORT id): no portrait if GemRB can draw none (an invisible helper speaker, or check what DialogHandler does with an empty portrait).

## Done when
A scenario shot of a script dialog with a DS portrait shows it, and one of a narration dialog shows no PC face; all scenarios pass.

## Depends on
- [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md)
