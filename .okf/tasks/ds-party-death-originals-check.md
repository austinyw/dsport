---
type: task
title: 'Party death: what DS1/DS2 show when every PC dies (user play)'
description: 'A user play of DS1 and DS2 (DOSBox) to see the originals'' game-over screen and text, and whether an all-unconscious party ends the game; the port''s rule and text are its own choice until then.'
status: draft
task_state: proposed
parent: ds-party-death-followup
priority: 8
size: S
depends_on: [/tasks/ds-party-death-followup.md]
touches: [gemrb/GUIScripts/darksun/DSDeathScreen.py, .okf/decisions/port-decisions.md]
tags: [ds1, ds2, gui, needs-user]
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
The "Game over" row says what the originals do (or the user keeps the port's choice), and the scenarios pass.
