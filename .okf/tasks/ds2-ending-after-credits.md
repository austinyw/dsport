---
type: task
title: 'DS2: decide what follows the won ending (credits shown twice, then back to the menu?)'
description: '5.FLI is itself an animated end-credits roll; the port then shows the D2CREDIT cards for REQUEST(19, .., 0, 1) and the game goes on in the temple. Decide whether to keep both credit sequences and end the game (main menu) after them.'
status: draft
task_state: open
parent: ds2-ending-cinematic
priority: 6
size: S
touches: [tools/translate/actions.py, gemrb/GUIScripts/darksun/TextScreen.py]
tags: [ds2, cinematics, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2: what follows the won ending

**Opened (agent, 2026-12-10):** from [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md).

## Context
- GPL 126@0x0642 plays `5.FLI` (track 41); the next tick runs `REQUEST(19, gname[8], 0, 1)`, the won GAME_OVER. The port maps them to `StartMovie("D2FLI5")` and `TextScreen("D2CREDIT")`.
- `5.FLI` is an animated credits roll (frame 700: "Music and voice ... Ralph 'Cooksy' Thomas"), so the player sees credits twice: the movie, then the nine RESOURCE.GFF credit cards (BMP 11166-11174).
- What DSUN.EXE does (decoded in [ds2-request-game-over-decode](/tasks/ds2-request-game-over-decode.md), row 19 of [DS2 REQUEST codes](/reference/ds2-request-codes.md)): the credit cards belong to the **FLI player**, not to REQUEST 19. Overlay 18's player shows the nine cards (BMP 11166-11174) right after it plays FLI 5 (ovr18+0x2A0C). So the original also shows credits twice: the 5.FLI roll, then the cards. REQUEST(19, .., 0, 1) then opens the in-game **SAVE** dialog (ovr23 entry +0x15). When that dialog closes, the main loop tears the world down, copies DARKSAVE.GFF over DARKRUN.GFF and goes back to the **main menu** (ovr25). A death (b = 0) skips the Save dialog and goes straight to that reset and the main menu. Neither path quits to DOS.
- After the cards close, the port leaves the party standing in the temple.

## Questions for the user
1. Keep the D2CREDIT cards after the 5.FLI credits, or drop one?
2. After the ending, return to the main menu (like DS1's ending should), or let the player keep playing?

## Worker notes (2026-12-12)
- Claimed by an unattended worker; both questions above are the user's call (design choice), so no code changed.
- Checked: `.okf/reference/ds2-request-codes.md` and `ds2-request-codes-rest` do not decode code 19 (GAME_OVER) either, so the original's behaviour can't yet inform the answer. Filed [ds2-request-game-over-decode](/tasks/ds2-request-game-over-decode.md) (proposed) to decode it; answering may wait for that or go ahead without it.
- Once answered: change `actions.py`'s REQUEST 19 mapping (drop or keep `TextScreen("D2CREDIT")`) and/or `TextScreen.py` to quit to the main menu after the cards, and extend `ds2_ending_movie`.

## Done when
The ending sequence matches the user's choice and `ds2_ending_movie` checks it.

## Decision (user, 2026-12-12)
Only one credit sequence, then save and go to the main menu:
- **Drop the D2CREDIT cards; keep 5.FLI.** The user keeps one sequence as long as the two are duplicates. Checked (agent, same day): the nine cards (BMP 11166-11174, in `extract/ds2/img/resource/bmp`) are a subset of the 5.FLI roll, same lettering. Every card's text is in the movie (sheet of every 40th frame from 560 on). The movie also credits the voice actors (Merle Madlin as Melantha ...), Tim August (voice director), region design support and the test supervisor, which the cards lack. So dropping the cards loses nothing.
- **Then, as DS2's REQUEST(19, .., 0, 1) does:** open the in-game Save dialog, and when it closes go back to the main menu (no further play in the temple). A death (b = 0) skips the Save dialog and goes straight to the main menu.
- Work: `actions.py`'s REQUEST 19 mapping (no `TextScreen("D2CREDIT")` after the movie; the Save dialog, then the main menu) and `TextScreen.py`'s `ENDINGS` if the cards no longer show there. `ds2_ending_movie` checks movie -> Save dialog -> main menu.
