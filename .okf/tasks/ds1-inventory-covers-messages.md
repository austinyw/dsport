---
type: task
title: 'Inventory window hides the end of message-window lines'
description: 'With the inventory open, the message window at the bottom left shows only the start of a line ("Too heavy a load to"): the inventory panel covers the rest. Make inventory feedback readable while the inventory is open.'
status: draft
task_state: done
parent: ds-carry-refusal
priority: 5
size: S
touches: [gemrb/GUIScripts/darksun/GUIINV.py, tests/scenarios/carry_refusal.json]
verify: [carry_refusal]
tags: [ui, inventory]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-13T07:30:00Z
---

## Goal
Result: GUIINV leaves the log visible below the inventory and restores it on close. The carry_refusal_message shot shows the full refusal at 1280x720.

A message shown while the inventory is open (carry refusal, can't-equip, curse) can be read whole.

## Context
Found by ds-carry-refusal: shot `carry_refusal_message` (scenario `carry_refusal`) shows "Too heavy a load to" in the message window at the bottom left; the inventory window (240..1040 x 60..660 at 1280x720) covers the rest of the line. `MsgSys` holds the full text, so it is only a layout issue. DS1 showed such messages in its own inventory screen.

## Approach
Either show inventory feedback in the inventory window itself (as GUIINV window 7 WIN_INVERR does for scroll learning), or move/raise the message window while WIN_INV is open. Check against the DS1 inventory screen captures.

## Done when
A scenario refuses a heavy item with the inventory open and a shot shows the whole "Too heavy a load to carry" line; carry_refusal still passes.

## Justification
Players can't read the refusal reason (or other inventory messages) without closing the inventory.
