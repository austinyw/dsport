---
type: task
title: 'Party death: give the port a working death screen and the original game-over rule'
description: 'GUIWORLD.DeathWindowEnd fails in the port (LoadWindow 17: "win cannot be null"), so the game pauses with no window after a party death; the port also ends the game on Player1''s death (protagonist mode 1), which may not be what DS1/DS2 do.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ds1, ds2, gui]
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
