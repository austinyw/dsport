---
type: task
title: 'DS2: decide what follows the won ending (credits shown twice, then back to the menu?)'
description: '5.FLI is itself an animated end-credits roll; the port then shows the D2CREDIT cards for REQUEST(19, .., 0, 1) and the game goes on in the temple. Decide whether to keep both credit sequences and end the game (main menu) after them.'
status: draft
task_state: needs-user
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
- What DSUN.EXE does for GAME_OVER with arg 3 = 1 (credits cards? main menu? quit to DOS?) is not decoded (ovr35 REQUEST dispatcher case 19).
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
