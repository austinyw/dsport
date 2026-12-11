---
type: task
title: 'DS2: play 5.FLI with CD track 41 as the final cinematic'
description: 'The original 1.10 has no in-game path to 5.FLI and its music (track 41). The user decided the DS2 port plays it as the ending cinematic, which is what its narration implies.'
status: draft
task_state: done
verify: [ds2_ending_movie]
priority: 7
size: M
depends_on: [/tasks/ds2-area-transition-cinematics.md]
touches: [tools/music.py, tools/build_game.py]
tags: [audio, ds2, cinematics]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T07:40:00Z
---

# DS2: play 5.FLI with CD track 41 as the final cinematic

## Goal
The DS2 port shows `5.FLI` with CD track 41 when the game is won.

## Context
- User's decision (2026-12-02, [ds2-class2-songs-decision](/tasks/ds2-class2-songs-decision.md)): "41 is supposed to be the final cinematic, that's what the words imply upon listening."
- [DS2 CD audio tracks](/engine/ds2-cd-audio.md): `n.FLI` plays track n + 36; `5.FLI` has no in-game trigger in 1.10 (only the startup debug switch reaches it), and its timing value is the fixed 4000.
- The other cinematics (`2.FLI`-`4.FLI`, GPL `REQUEST(6, ...)`) are [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md); build on how that task plays an FLI with its track.

## Approach
1. Find where DS2 ends: the GPL that runs after the final fight (look for the end-game request or the credits call) and what 1.10 shows there.
2. Play `5.FLI` with track 41 at that point, before the credits. The credits are ready: `TextScreen("D2CREDIT")` plays DS2's nine credit cards (BMP 11166-11174, the `D2CREDIT` 2DA written by `cinematics.ds2`; [ds2-intro-cinematic](/tasks/ds2-intro-cinematic.md)).
3. Scenario: the end trigger starts the cinematic and its music.

## Done when
Winning DS2 in the port plays `5.FLI` with track 41, and a scenario covers the trigger.

## Result (2026-12-10)
**Result:** done. Winning DS2 (the fourth relic) plays `5.FLI` with CD track 41, then DS2's credit cards, then returns to the start menu; scenario `ds2_ending_movie` (PASS, 186 s).

- **1.10 does reach 5.FLI**: GPL 126@0x0642 `REQUEST(6, gname[8], 5, 0)`, in the object-1318 NOORDERS handler's `(gnum[26] & 3584) == 2048` branch (the state the fourth relic leaves, GPL 124@0x0351); the next tick (gnum[32] == 1) runs `REQUEST(19, gname[8], 0, 1)`, the won GAME_OVER (the deaths pass `0, 0` / `3, 0`). The old "no in-game path" came from `extract/ds2/gpl/gpl126.gpl`, a listing cut off at 0x00a0 (pitfalls.md). 5.FLI itself is an animated end-credits roll (checked frame 700: "Music and voice ...").
- `core._bit_test`: `(v & k) == c` for any c within k (here BitCheck 2048 and not 512 / 1024). It also translates 36 other DS2 comparisons: `todo_summary.py ds2` main 4212 -> branch 4240 sites (comparison TODOs 829 -> 792, conditions assumed true 1101 -> 1078, translated lines 11499 -> 11782); the rise is 27 "assignment not expressible" + 11 value TODOs inside bodies that are now reached instead of skipped whole.
- `fli2mve`: `MOVIES` adds 5 (`D2FLI5.mve`, 1398 frames x 113.6 ms over track 41's 158.8 s). PIL could not read 5.FLI (`OSError: buffer overrun` on frame 0's BRUN), so `fli2mve._decode` is our own FLI decoder. It matches PIL bit for bit on 4.FLI and on 2/3.FLI until their first mid-movie palette chunk (2.FLI frame 80), which PIL ignored: 2.FLI and 3.FLI had stray wrong colours from there on (frame 150 side by side: white specks on the figures with PIL, clean now).
- `actions.py`: DS2 `REQUEST(19, who, 0, 1)` -> `TextScreen("D2CREDIT")`. `TextScreen.py`: `ENDINGS = ("D2CREDIT",)` is never skipped as an intro under `SkipIntroVideos`, and closing it quits to the start menu (else the translated block, whose GB03T0 timer is reset to 0, shows the credits again every tick).
- `DSPsionics.Tick` raised `RuntimeError: No game loaded!` on every tick after any quit to the start menu (also the pause menu's Main menu): now caught (GemRB still logs one "Runtime Error" line per tick there).
- Follow-ups: [ds2-ending-after-credits](/tasks/ds2-ending-after-credits.md) (5.FLI and the cards both show credits; main menu or keep playing: user's call). [ds2-ending-sequence](/tasks/ds2-ending-sequence.md) noted: its 2048 branch is done here.

**Merge with main (2026-12-10, after finish refusal 1):** `pitfalls.md`: both sides appended entries, kept both. `translator-internals.md` REQUEST table: row 19 (GAME_OVER) now combines main's note (DS1's only death call, GPL 20's wrong riddle answer, is not reached by any translated path) with this task's DS2 won ending (`TextScreen("D2CREDIT")`); row 20 (COUNT_CREATURES) is main's (gap-cond-engine-gnum). No code conflict. Gate after the merge: DS1 14/14, DS2 13/13, finish precheck passed.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: .md REFUSED conflict .okf/translation/translator-internals.md ds2-ending-cinematic: merge conflict in .okf/project/pitfalls.md, .okf/translation/translator-internals.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/project/pitfalls.md CONFLICT (content): Merge conflict in .okf/project/pitfalls.md Auto-merging .okf/translation/translator-internals.md CONFLICT (content): Merge conflict in .okf/translation/translator-internals.md Auto-merging tools/translate/actions.py Automatic merge failed; fix conflicts and then commit the result.
