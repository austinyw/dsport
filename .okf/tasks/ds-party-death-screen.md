---
type: task
title: 'Party death: give the port a working death screen and the original game-over rule'
description: 'GUIWORLD.DeathWindowEnd fails in the port (LoadWindow 17: "win cannot be null"), so the game pauses with no window after a party death; the port also ends the game on Player1''s death (protagonist mode 1), which may not be what DS1/DS2 do.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ds1, ds2, gui]
verify: [party_death_screen, party_death_player1_alone, esc_menu, pause_save_quit, pause_save_name, ui_hotkeys, store_window]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T03:10:00Z
---

# Party death: give the port a working death screen and the original game-over rule

**Opened (agent, 2026-12-04):** seen while reproducing [upstream-all-pcs-dead-null](/tasks/upstream-all-pcs-dead-null.md).

## Goal
When the party dies, the player sees a death screen with Load / Quit (or what DS1/DS2 show), and the game ends under the same condition as in the original.

## Context
- With every PC killed (Death effect, `pre_globals` `DS_AREA` 1042), the run log shows `GUIWORLD.py:139 DeathWindowEnd`: `GemRB.LoadWindow(17, GUICommon.GetWindowPack(), ...)` → `RuntimeError: win cannot be null`, after `Couldn't find 'deathand'` (the movie). `DeathWindowEnd` has already called `GemRB.GamePause(1, 3)`, so the game is left paused with the GUI hidden and no window: a soft lock.
- `GUIScripts/darksun/Game.py` `EnterGame` sets `GameSetProtagonistMode(1)`: the game ends as soon as Player1 dies, even with others alive. Check what DS1 and DS2 do (likely game over only when the whole party is dead, which is mode 2) from the manuals or the exe, and pick the mode to match ([GemRB facts](/engine/gemrb-facts.md), "Whole party dead").
- Prefer GemRB's own mechanism: a darksun `DeathWindowEnd` override or a window 17 in the port's GUI pack, not a parallel system.

## Done when
A scenario kills the party and sees the death window (shot), and a second checks the game-over condition (Player1 alone dying) against the original's rule.

## Result (2026-12-12)
**Result:** done. The whole party dead opens the port's death screen, and Player1 dying alone no longer ends the game.
- **Rule:** neither manual states a game-over rule, but both let the player pick any of the four PCs as leader ("Choose party leader", "Click on Leader to make that character the party's leader") and raise a dead PC (CON caps raises), so there is no protagonist. `Game.EnterGame` now sets protagonist mode 2 (game over once every PC has a `STATE_NOSAVE` / `_DEAD_STATES` 0xfc0 bit). An unconscious PC (`DSDeathBand`, `STATE_HELPLESS`) does not count. An all-unconscious party bleeds out to -10 and then ends the game.
- **Screen:** `DSDeathScreen.Install()` points `GUIWORLD.DeathWindowEnd` at its `Open()`: the pause menu's window (`DSPauseMenu.MakeWindow` / `SetView`, split out of `Open` / `_ShowView`) aliased `DSDEATH`, modal over the paused game. It says "Your party has perished." and has the buttons Load game (only when saves exist: back to Start, whose `OnLoad` opens its load view on `DSOpenLoad`), Main menu and Exit game. There is no `deathand` movie and no window 17.
- **Mode 2 crash guards** (0.9.5 `CanPartyRest` / `CanSave` deref `GetPC(0, true)`, null with the whole party dead, gemrb-facts "Whole party dead"): `DSMenuButtons.Rest` (button and Z) returns when `DSDeathScreen.PartyDead()`. `DSEscGuard` opens no pause menu (and so no Save) over a dead party.
- **Evidence:** `party_death_screen` PASS 3/3 (4 deaths, `[DSDeathScreen] open`, no "win cannot be null", rest + Esc over it survive; shot `build/harness/runs/20261212-104534-party_death_screen/shots/party_death_screen.png`: the panel with MAIN MENU / EXIT GAME over the dead party). `party_death_player1_alone` PASS 3/3 (Player1 dead, Player2 alive, no death screen; killing the rest opens it). `--prove`: both FAIL on main's game (0/3, 2/3), PASS here. `esc_menu`, `pause_save_quit`, `pause_save_name`, `ui_hotkeys` and `store_window` PASS.
- **Not exercised:** the Load game button (the scenarios have no saves) and DS2 (same darksun GUIScripts). Both are in [ds-party-death-followup](/tasks/ds-party-death-followup.md).
