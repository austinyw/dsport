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

Result (2026-12-17): the dialog panel follows `SHOW_PIC` page by page, in talk dialogs and script dialogs, with a released GemRB. `SHOW_PIC` is now an action on the way to the next page (`ApplySpell("DSPIC<id>",Myself)`, opcode 107 through our instant action 414); `tools/translate/dlgportraits.py` drops the changes that change nothing and sets the speaker's own portrait back at the end. DS1: 2,767 changes in 77 dialogs, 51 portraits. DS2: 9,726 changes in 172 dialogs, 69 portraits. A dialog that goes over the size budget with portrait actions is first rebuilt without them (`driver.build_tries()`), before any other precision is given up (verifier fail 1: with the actions, DS2 G0530001 lost nine random switches). Those dialogs show the speaker's own face throughout; the build names them ("dialogs too big with portrait actions"): 22 in DS1, 128 in DS2 ([Portrait switching in big dialogs](/tasks/dialog-portraits-big-dialogs.md)). `todo_summary.py` totals, main / this branch: ds1 951 / 951, ds2 3520 / 3520 (3526 before the fix); after merging main (2026-12-18): ds1 945 / 945, ds2 3517 / 3517, G0530001.DLG 2,064,942 bytes on both, DS1 suite 286/287 (only `clone_getxy_dialog`, failing on main too: baseline-regression-2026-12-18-1; G0290001.DLG byte-identical to main's), DS2 suite passed; G0530001.d is 5,580,728 bytes on both, with no "dialog too big" line. What the player sees: the Blind One's face on his line in Tanelyv's dialog and Tanelyv's own on the next (`dialog_portrait_switch`), the captors' faces on their lines (`dialog_portrait_restore`). Most extra ids are a second character answering (Blind One, the prisoners' captors, the slaves' leader); the rest are speakers that share a dialog, each with a face of its own, told apart by their `Name()` first-page triggers (DS65: 8, DS60 and DS243: 9). Limits: the first page shows the speaker's own portrait, and the name before the text stays the owner's ([Second speaker's name](/tasks/dialog-second-speaker-name.md)). How it works: [Dialog continue window](/engine/dialog-continue-window.md), Portrait switching.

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

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The branch makes DS2's G0530001 (GPL 53) exceed the dialog size budget, so the driver falls back to a less exact build. Nine random switches (GPL 53@0x00d5, 0x0344, 0x03fa, 0x045f, 0x0637, 0x06e8, 0x0b02, 0x0b5a, 0x0bca) are now "fixed to its first case (dialog too big)", two dialog calls (GPL53@0x0082 and 0x06cf) are reported as run by no script because speaker 101 is no actor, and the .d file shrinks from 5.6 MB to 1.1 MB. Main's DS2 build (c8f86679) has none of these lines, and its tools/, ref/ and gemrb/ match this branch's merge base except for `tools/hooks/claude_guard.py`, so the branch causes it. The likely cause, which I did not test, is the portrait actions that `show_pic` adds to the pending actions, which would stop states and paths from merging. Fix it so that G0530001 builds at main's level again, for example by keeping portrait actions out of the merge and budget keys or leaving out ones that change nothing while building, then rebuild DS2 and confirm the total is back to 3520 or lower. If some loss can't be avoided, state why and what players lose. Either way, put the before/after `tools/todo_summary.py` totals for ds1 and ds2 in the task's result line, as AGENTS.md requires.

- check-done-when: pass - My runs of `dialog_portrait_switch` (8/8 expects) and `dialog_portrait_restore` (4/4) passed, their shots show the Blind One's face on his line and Tanelyv's own on the next, and `harness.py --all` passed 278/278 on DS1 and 85/85 on DS2.
- check-scenarios: pass - Both new scenarios use talk and continue steps through the real translated dialogs and count portrait pixels in shots; raw `do` steps only place the second creature or reset GF316 for a second talk, and no expect reads those back.
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` shows only the two added scenario files, with no existing scenario changed.
- check-todo-delta: fail - The branch changes `tools/translate/` but its result line gives no before/after site totals, and `todo_summary.py` shows DS1 at 951 on both sides but DS2 rising from 3520 on main to 3526 here, with no reason stated.
- check-followups: pass - The only task filed, `dialog-second-speaker-name` (the name printed before the text), is new scope and not part of this task's "Done when".

## Finish

### Finish refusal 1 (2026-12-18)

Reason: onflict tools/build_game.py dialog-portrait-switch: merge conflict in .okf/tasks/index.md, tools/build_game.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging .okf/translation/translator-internals.md Auto-merging tools/actors.py Auto-merging tools/build_game.py CONFLICT (content): Merge conflict in tools/build_game.py Auto-merging tools/rules.py Auto-merging tools/translate/driver.py Automatic merge failed; fix conflicts and then commit the result.
