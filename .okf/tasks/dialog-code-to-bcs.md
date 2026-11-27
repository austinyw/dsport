---
type: task
title: 'Text-free dialog code run by a script'
description: 'Loops and branches with no text that dialogs skip or collapse (94 loops in 76 dialogs, 3 last-resort collapses) run as BCS started by the dialog.'
status: draft
task_state: done
priority: 2
size: L
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/bafbuild.py, tools/translate/driver.py, tests/scenarios/dialog_call_loop.json]
tags: [dialog, translator, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:00:00Z
---

# Text-free dialog code run by a script

## Goal
The effects that [oversized-dialogs](/tasks/oversized-dialogs.md) dropped happen in game. That task made dialogs fit by skipping or collapsing code that has no text:
- **Skipped loops** (`text-free loop not run (needs BCS)`): 94 loops in 76 dialogs (count from 2026-11-26). Examples: random loot (G0040001, the Announcer), merchant stocking (G1850AA6, G18505B1, G1160025), NPCs walking (G1660001), and many S1xx script dialogs (chunks 173, 109, 116, 194, 203).
- **Last-resort collapses** (`text-free IF assumed true`, `random switch fixed to its first case`): 3 lines in the chunk 21/28 guard-hostility dialogs (S02101C2/S028045C entry points). A guard is made hostile even when absent (harmless), and the guards always walk to the first column instead of a random one.

**Result (2026-11-26):** the dialog sets a call variable, and the host scripts run the code as bafbuild resumable units up to the loop exit or join point ("Dialog calls" in [Translator internals](/translation/translator-internals.md)). Talk dialogs use LOCALS in the speaker's script. Script dialogs use GLOBAL, claimed by one host copy. Skipped-loop TODOs 97 → 0, the collapsed IF is now a call, and 60 call blocks are in 42 scripts. Scenario `dialog_call_loop`: Arantarl's dialog gives 6 butterfly wings through DS2210's script, which is placed 9 times. Still open: the random switch collapse (GPL 21@0x047c, 2 lines) stays, because it picks a value the later dialog uses. The called code keeps its own TODOs: the Announcer's arena spawns (GPL 2) need CLONE of computed objects and register fields. Merchant stock loops (GPL 185) now run as scripts (15 TODOs each); [shops-to-sto](/tasks/shops-to-sto.md) may replace them with STO contents.

## Context
- [Translator internals](/translation/translator-internals.md), "Size control" (`silent_body`, the collapse retry).
- [Script resumable handlers](/translation/script-resumable-handlers.md): bafbuild already turns branchy text-free GPL into BCS blocks (cut at MAX_DEPTH or path limits, `P<…>` resume globals).
- IE dialog actions can't branch: a dialog can only fork transitions, which multiplies states. A script can branch.

## Approach
At a skipped loop or collapsed fork, the dialog emits `SetGlobal("<call var>","GLOBAL",1)` (plus any static-environment values the code needs). bafbuild translates the GPL range from that point to the loop exit, or to the join point, as resumable units in the speaker's dispatch script (or the area script), guarded by the call variable, and resets the variable at the end. The ordering changes slightly: the effects run after the dialog's queued actions, which is fine for loot, stock and movement.
- Merchant stocking overlaps [shops-to-sto](/tasks/shops-to-sto.md): once stores exist, stock loops may become STO contents instead. Check before translating those.
- Keep the dialog-side TODO count as the metric: `grep -c "text-free loop not run" work/ds1/src/todo/*.txt`.

## Done when
A scenario shows a skipped loop's effect in game (e.g. the Announcer's random loot reaching the party). The skipped-loop TODO count drops, and the collapse lines are gone, or are expressed by the script.

## Depends on
- Nothing: this task can start now. Coordinate stock loops with [shops-to-sto](/tasks/shops-to-sto.md).
