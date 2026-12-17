---
type: task
title: 'DS2 travel: walking into an exit drops its dialog actions'
description: 'Walking into D2RG01 Exit0 (MoveToPoint) opens S0304D5A but transition 15''s actions (LeaveAreaLUA, gflag[83], gnum[22]) never run and object 3508''s encounter dialog S045D078 opens next; a click on the exit works. Find why and make walking in work, as in the original game.'
status: draft
task_state: done
verify_none: 'docs only: GemRB cannot take a travel region on a plain walk (CannotPassEntrance), recorded with source lines; no code or scenario changed'
priority: 4
size: S
depends_on: [/tasks/ds2-d2rg01-exit-encounter.md]
touches: [tools/translate/dlgbuild.py, gemrb/GUIScripts/darksun/DSHotkeys.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel: walking into an exit drops its dialog actions

**Opened (agent, 2026-12-03):** from [ds2-d2rg01-exit-encounter](/tasks/ds2-d2rg01-exit-encounter.md). Its scenario `ds2_exit_d2rg01` clicks Exit0 and passes. The first try there walked in instead: a `do` MoveToPoint([6090.4224]) from (5850,4224) reached (6088,4230), dialog S0304D5A opened, `continue` chose transition 15, the harness reported "trace var mismatch" (its actions never ran) and S045D078 (object 3508's NOORDERS loop PN3508_1, GPL 45@0x0a46) opened next. With `PN3508_1 = 9` the exit script did not run at all.

In the original game the player walks onto exits, so a walk-in should work. Leads: how a walk-in reaches the GPL (the region's script vs InfoPoint::CheckTravel / Map::UseExit, which return early on CT_SELECTED / CT_GO_CLOSER), and whether the encounter dialog interrupts the exit dialog's actions.

## Done when
A scenario walks (not clicks) into a DS2 exit and travels, or the task records why GemRB cannot do it.

**Evidence (portrait-column-hides-area-edge, 2026-12-11):** a *click* on Exit0 hits the same race under load. With the column hidden, a click at D2RG01 x 6120 opened S0304D5A every time, but after Yes the party travelled in only 2 of 4 parallel runs (`-j4`, dummy video); every failing run loaded `s045d078.dlg` (object 3508's encounter, report: "trace var mismatch", "steps finished while still in dialog"), no passing run did. With `pre_globals` `PN3508_1 = 9` the same click travelled 4 of 4 (and a No reply closed it cleanly 4 of 4). `ds2_exit_d2rg01` (centre x 6094, loop on) failed 1 of 9 runs the same way. So the encounter's NOORDERS dialog taking over is the likely cause for clicks too, not only walk-ins.

**Evidence (baseline-regression-2026-12-12-1, 2026-12-12):** `ds2_exit_d2rg01` (click, loop on) then failed on every run (2 baseline runs + 8 alone) the same way, after hotkeys-in-stock-windows changed DSHotkeys.py. The old file passed 5 of 5, and so did the new one with all three of its changes disabled (the H `KEYMAP` entry, `Center`, `ProxyTopWindows`); disabling any one or two of them still failed, though the entry only feeds the key-list window and nothing pressed H or opened a top window. That points to timing (the NOORDERS loop's dice and Player1's idle tick), not logic. The scenario now holds the loop off with `pre_globals` `PN3508_1 = 9` (3 of 3 pass), so no suite scenario covers the race any more; this task does.

**Result (agent, 2026-12-13):** GemRB cannot do a walk-in, by design, in 0.9.5 and in master alike. `Map::UpdateScripts` passes an ST_TRAVEL region an actor only when `!Actor::CannotPassEntrance(exitID)` (`core/Map.cpp:597`, `core/Scriptable/Actor.cpp:10823`), which means `lastExit == exitID` and `IF_USEEXIT` set. Only `Actor::UseExit(exitID)` sets those: a click on the exit (`GameControl.cpp:2384`, every PC for a party exit) or a `MoveToObject` onto the region (`GSUtils.cpp:1647`). A plain walk (MoveToPoint, a ground click, or the harness `move`) stops inside the box and nothing happens. Checked in the live game (main build): the whole party walked to (6094,4224) at D2RG01 with PN3508_1 = 9 and ended at x 6035-6067 inside Exit0 after 120 ticks, with no dialog. The harness version (scenario ds2_exit_walk_in, whole party `move`) failed with `dialog did not start` and was removed. The task's first try (a `do` MoveToPoint that did open S0304D5A) is not explained by this; most likely that scenario had first clicked the exit and the click left `lastExit`/`IF_USEEXIT` set (`UseExit` stays set until a later `UseExit(0)`), so the walk finished the earlier order (not verified, the old scenario is gone). Recorded in gemrb-facts (Party, travel, areas) and in pitfalls. Follow-ups: [ds2-exit-encounter-race](/tasks/ds2-exit-encounter-race.md) (the NOORDERS race this task's evidence found, which no scenario covers now) and [ds-exit-walk-in-trigger](/tasks/ds-exit-walk-in-trigger.md) (walk-in exits as in the original, if the user wants them).
