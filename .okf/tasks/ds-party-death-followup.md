---
type: task
title: 'Party death: check the Load game button, DS2, and what the originals show'
description: 'ds-party-death-screen left three things unchecked: its Load game button (scenarios had no saves), the screen in DS2, and what DS1/DS2 actually show (and whether an all-unconscious party ends the game) when the party dies.'
status: draft
task_state: done
parent: ds-party-death-screen
priority: 6
size: S
depends_on: [/tasks/ds-party-death-screen.md]
verify: [party_death_load_game, ds2_party_death_screen, party_death_screen]
touches: [gemrb/GUIScripts/darksun/DSDeathScreen.py, gemrb/GUIScripts/darksun/Start.py, tests/scenarios]
tags: [ds1, ds2, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T11:00:00Z
---

# Party death: check the Load game button, DS2, and what the originals show

**Opened (agent, 2026-12-12):** left over from [ds-party-death-screen](/tasks/ds-party-death-screen.md).

## Goal
The death screen's three paths are covered in both games, and its text and rule match the originals as far as they can be checked.

## Justification
`ds-party-death-screen` proved the screen and the mode 2 rule on DS1 only. Its Load game button (shown only when saves exist; Start opens its load view on `DSOpenLoad`) never ran. The manuals state no game-over rule and show no death screen, so the port's text ("Your party has perished.") and its rule (every PC dead, unconscious not counted) were chosen, not checked.

## Work
- A scenario that saves (``DSHarness`` save helper), kills the party, presses `["DSDEATH", "Load game"]` and sees Start's load view.
- The same death scenario on DS2 (`--ds2`).
- Optional, by a user play in DOSBox or from the exe: what DS1/DS2 show when every PC is dead, and whether a party that is all unconscious ends the game at once. Adjust the text or the rule if they differ.

## Done when
The Load game and DS2 scenarios pass, and the text and rule are either matched to the originals or marked as the port's choice in `.okf/decisions/port-decisions.md`.

## Result
**Result (agent, 2026-12-12):** done. `party_death_load_game` (DS1) saves, kills the party, checks the death screen lists Load game, presses it and sees Start's load view open at once with that save first; pressing Load restores `DS_LOADTEST=7` and a living party (pass). `ds2_party_death_screen` is `party_death_screen` on a fresh DS2 new game: death screen opens, no window-17 error, Rest/Esc guarded (pass). No code change was needed. The originals were not played (needs a user): the text and rule are recorded as the port's choice in `.okf/decisions/port-decisions.md` ("Game over" row), and the DOSBox check is filed as [ds-party-death-originals-check](/tasks/ds-party-death-originals-check.md) (proposed). The ~57 bare `GUIScript/ERROR: Runtime Error:` lines after quitting to the start menu also appear on main's `load_game` (87x), so they are not from this task.
