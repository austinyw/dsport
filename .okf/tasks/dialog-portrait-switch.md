---
type: task
title: 'Dialog portrait switching'
description: 'Show the portrait DS picks per dialog line (SHOW_PIC) when one speaker''s dialog uses several, not only the speaker''s main portrait.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/dialog-speaker-portraits.md]
touches: [tools/translate/, tools/plain/dsrc.py, tools/actors.py, tools/build_game.py, tools/gen_ids.py, gemrb/override/]
verify: [dialog_portrait_switch, dialog_portrait_restore, script_dialog_portrait, big_dialog]
tags: [dialog, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T22:00:00Z
---

# Dialog portrait switching

## Goal
[Dialog speaker portraits](/tasks/dialog-speaker-portraits.md) gives each speaker one portrait: the PORT id its talk dialogs show most. 32 speakers' dialogs show several (build line "several ids", e.g. oid 115: 10 ids, oids 1288-1290: 18/21-24, many 32/84 pairs), so DS shows another face on some lines (a second character speaking, a reaction).

Result (2026-12-17): the dialog panel follows `SHOW_PIC` page by page, in talk dialogs and script dialogs, with a released GemRB. `SHOW_PIC` is now an action on the way to the next page (`ApplySpell("DSPIC<id>",Myself)`, opcode 107 through our instant action 414); `tools/translate/dlgportraits.py` drops the changes that change nothing and sets the speaker's own portrait back at the end. DS1: 3,201 changes in 81 dialogs, 55 portraits. DS2: 14,782 changes in 190 dialogs, 74 portraits. Most extra ids are a second character answering (Blind One, the prisoners' captors, the slaves' leader); the rest are speakers that share a dialog, each with a face of its own, told apart by their `Name()` first-page triggers (DS65: 8, DS60 and DS243: 9). Limits: the first page shows the speaker's own portrait, and the name before the text stays the owner's ([Second speaker's name](/tasks/dialog-second-speaker-name.md)). How it works: [Dialog continue window](/engine/dialog-continue-window.md), Portrait switching.

## Context
- [Dialog continue window](/engine/dialog-continue-window.md): GemRB's DialogHandler draws `CopyPortrait(1)` (the speaker's SmallPortrait) at each state it shows.
- Only effect opcode 107 (portrait change, FXOpcodes `target->SetPortrait`) changes a portrait at runtime; no script action does.

## Approach
- In DialogBuilder, keep the current SHOW_PIC id per state (not only a count); where it differs from the speaker's default, have the transition into that state change the speaker's portrait (a SPL with opcode 107 cast by ApplySpellRES, one per id, or a small engine action), and restore it at dialog end.
- First check whether the extra ids are other speakers (a dialog where two creatures talk) or the same creature: the first would rather want the other creature as speaker.

## Done when
A scenario shot of a line with a second portrait shows it, the next line shows the speaker's own; all scenarios pass.

## Depends on
- [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md)
