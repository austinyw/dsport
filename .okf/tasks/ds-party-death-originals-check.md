---
type: task
title: 'Party death: what DS1/DS2 show when every PC dies (user play)'
description: 'A user play of DS1 and DS2 (DOSBox) to see the originals'' game-over screen and text, and whether an all-unconscious party ends the game; the port''s rule and text are its own choice until then.'
status: draft
task_state: open
parent: ds-party-death-followup
priority: 8
size: S
depends_on: [/tasks/ds-party-death-followup.md]
touches: [gemrb/GUIScripts/darksun/DSDeathScreen.py, .okf/decisions/port-decisions.md, tools/build_game.py, tools/build_ds2.py]
tags: [ds1, ds2, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Party death: what DS1/DS2 show when every PC dies (user play)

**Opened (agent, 2026-12-12):** left over from [ds-party-death-followup](/tasks/ds-party-death-followup.md), whose optional originals check needs a user play.

## Goal
The port's game-over rule and death screen text match DS1/DS2, or stay the port's choice by the user's word.

## Justification
The manuals state no game-over rule and show no death screen, so the port's "Your party has perished." and its rule (every PC dead; an all-unconscious party goes on) are marked as the port's choice in `.okf/decisions/port-decisions.md` ("Game over"). Only a play of the originals can check them.

## Work
- User, in DOSBox: in DS1 and in DS2, let every PC die; note the screen, its text and its choices. If possible, also let every PC fall unconscious (0 to -9 HP) and see whether the game ends at once.
- Agent: adjust `DSDeathScreen.TITLE`, its buttons, or the protagonist mode / `PartyDead` rule to match, update the "Game over" row and the scenarios `party_death_screen`, `ds2_party_death_screen`, `death_unconscious_band`.

## Done when
The death screen shows the original picture (RESOURCE.GFF BMP 10004, each game's own copy, extracted from the player's install at build time, never committed) with the port's rule and buttons kept; the "Game over" row in port-decisions.md says so; `party_death_screen`, `ds2_party_death_screen` and `death_unconscious_band` pass and assert the picture is shown.

## User answer (2026-12-19)
The originals (DS2 capture `E:/games/Dark Sun 2/capture/dsun_036.png`) show the bloody blade with "YOUR PARTY HAS BEEN DEFEATED", then go straight to the main menu. Keep the port's choice (its rule: the game ends only when every PC is dead; its Load game / Main menu / Exit choices), but show the original image too. The picture has its caption drawn in, so the port's own title line is not shown a second time. The all-unconscious rule stays the port's choice (the capture does not show it).

## Capture finding (2026-12-18)

User reports return to main menu and approves keeping Load and Main menu choices. Use the original picture if available. DS2 capture `E:/games/Dark Sun 2/capture/dsun_036.png` shows the blade and “YOUR PARTY HAS BEEN DEFEATED”. RESOURCE.GFF BMP 10004, frame 0 decoded upright, matches 27,179 of 27,300 palette indices at (68,24), 182 by 150. PAL 1000 matches all 52 used colours within 3 per channel. DS1 has its own 182 by 150 version at the same ID with a different palette. Extract from each install at build time. UI and tests still pending. The capture does not establish the all-unconscious rule.

## Open questions (agent, 2026-12-17)
Unattended worker session: nothing can be checked without the user's DOSBox play, so no code changed. For the user, in DS1 and in DS2:
1. When every PC dies, what does the game show: a death screen (its text and choices), a cutscene, or does it go straight back to the main menu?
2. When every PC is unconscious (0 to -9 HP) and nobody is left standing, does the game end at once, or does it go on (for example, until a PC bleeds out or an enemy finishes them)?
3. Or: keep the port's choice ("Your party has perished." with Load game / Main menu / Exit game; ends only when every PC is dead).

Hint from the DS2 exe, not a substitute for the play: REQUEST 19 GAME_OVER with b = 0 (a scripted death) takes a "death path" that tears the world down, copies DARKSAVE.GFF over DARKRUN.GFF and goes straight to the main menu with no screen of its own ([ds2-request-codes](/reference/ds2-request-codes.md), line 34). Whether an all-PC death in combat takes the same path is not decoded.
