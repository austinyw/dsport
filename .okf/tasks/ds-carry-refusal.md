---
type: task
title: 'Refuse an item move above the DS1 max press ("Too heavy a load to carry")'
description: 'DS1 refuses to put an item on a PC whose load would pass the STR max press; GemRB only halves the speed there. Port the refusal if GemRB has a native hook for it.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/ds-encumbrance-rule.md]
touches: [gemrb/GUIScripts/darksun/DSCarry.py, gemrb/GUIScripts/darksun/Game.py, tools/items.py, tests/scenarios/carry_refusal.json]
verify: [carry_refusal, encumbrance]
tags: [rules, inventory]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T20:00:00Z
---

# Refuse an item move above the DS1 max press

## Goal
Giving, picking up or dragging an item onto a PC whose load would go above their STR max press fails with DS1's "Too heavy a load to carry" message, as in DSUN.EXE.

## Context
- [Character rules](/gameplay/character-rules.md), Encumbrance: the DS1 check is in module 24 (file 0x6f248..0x6f2ac): a sum from far call segtab 0x18:0x344 (resident file 0xd9a4, args char, &local, 0x10000, 0, 0), minus the char record's word +0x0e (0x47-byte records at [0x1661]), compared with the max press `cap(char, 1)`; failure shows DGROUP 0x19b0 "Too heavy a load to carry". What the sum and the +0x0e word are is not yet decoded (likely the load with the new item, and something not counted).
- `strmod.2da` WEIGHT_ALLOWANCE is already the max press ([task](/tasks/ds-encumbrance-rule.md)), so `GemRB.GetMaxEncumbrance(pc)` gives the limit in lb.
- Native first ([Working rules](/project/working-rules.md)): check whether GemRB's inventory GUI (GUIINV drag/drop, `GemRB.DropDraggedItem`) or pickup already refuses overweight moves somewhere before adding a check in our GUIScripts.

## Approach
Decode the sum function enough to know which weight DS1 compares. Then add the check where our GUIScripts move items (inventory drop, give to another PC, ground pickup), with the DS1 string in the TLK.

## Done when
A scenario loads a STR 10 PC to near 115 lb and checks that a further heavy item is refused with the message while a light one is accepted.

## Result
Done (2026-12-13). GemRB has no native overweight refusal (GemRB_DropDraggedItem checks distance, exclusion, curse, ID, usability; weight only feeds Actor::GetEncumbranceFactor), and GUIScript cannot read an ITM weight. `tools/items.py` now writes `dscarry.2da` (WEIGHT per converted item, the ITM weight IE_ENCUMBRANCE sums, plus a MESSAGE row with the TLK strref of `Too heavy a load to carry`). `DSCarry.py` (installed from `Game.EnterGame`) wraps `GemRB.DragItem` to record the source (PC or ground/container) and `GemRB.DropDraggedItem`: a drop onto another PC, or from the ground, that would take the PC's load above `GetMaxEncumbrance` is refused (item stays on the cursor, message shown, `DSCarry.Refused` logs it). Drops to the ground and moves within one PC's own inventory are never refused. Scenario `carry_refusal`: STR 10 PC at 95/115 lb refuses a 75 lb item from Player2 (`load 95 + 75 lb > 115`), then accepts a 20 lb one (load 95 -> 115); `harness.py --prove carry_refusal`: main FAIL, this build PASS. The DS1 sum function and the char record's +0x0e word were not decoded: the port compares target load + item weight, as the Goal states (follow-up ds1-carry-sum-decode).

Verifier fail 1 fixed (2026-12-13): the scenario now gives both items through real clicks. Doing so showed that no item could reach another PC at all: DS's portrait column (`DSPortraitColumn.py`) had no `IE_ACT_DRAG_DROP_DST` action, and a GemRB `Button` ignores a click while an item is dragged unless it has one (`Button::OnMouseUp`, ship tree). The portrait buttons now drop the cursor item on their PC (`DSPortraitColumn.DropItem` -> `InventoryCommon.OnDropItemToPC`). `carry_refusal`: a double click on Player2's portrait opens the inventory, a click on WIN_INV control 44 (slot 36, DI01022) picks the item up, a click on Player1's portrait is refused (cursor keeps it, `DSCarry.Refused`, load unchanged, `MsgSys` text holds "Too heavy a load to carry", shot `carry_refusal_message`), a click on control 44 puts it back, and DI01036 from control 45 is accepted (load 95 -> 115).

## Verifier

### Verifier fail 1 (2026-12-13)

Reasons: The carry_refusal scenario drives the refusal by calling the wrapped `GemRB.DragItem` / `GemRB.DropDraggedItem` directly from `py` steps, so it never tests the player path through the inventory UI. Rework it (scenario `"input": "game"`) so the heavy and light items reach Player1 through real harness clicks: open the inventory, click an item in Player2's inventory to pick it up, then click Player1's portrait (GUICommonWindows -> InventoryCommon.OnDropItemToPC), and keep the asserts on the cursor state, `DSCarry.Refused` and the load. Also check that the refusal message is actually shown, for example with a message-window or screenshot check, not only that the strref resolves to "Too heavy a load to carry".

- check-done-when: pass - I ran `tools/harness.py --prove carry_refusal`: main's game FAILs and this build PASSes, and the run log shows "[DSCarry] Player1 refuses DI01022: load 95 + 75 lb > 115" and then "light accepted, load 95 -> 115" for a STR 10 PC with a 115 lb max press.
- check-scenarios: fail - Both the heavy and the light move in `carry_refusal.json` are direct `py` calls to `GemRB.DragItem` / `GemRB.DropDraggedItem(1, -3)`, the wrapped functions themselves, instead of a player drag through the inventory window or a portrait (InventoryCommon / GUICommonWindows OnDropItemToPC), though the harness supports real clicks (`"input": "game"`, click_*.json).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/carry_refusal.json`; no existing scenario changed.
- check-todo-delta: n/a - This is a GUIScripts and items-table task, not a ds1_/ds2_ translator change.
- check-followups: pass - The only new task file, `.okf/tasks/ds1-carry-sum-decode.md`, covers decoding the DSUN.EXE sum and the +0x0e word, which the task's Approach mentions but its "Done when" does not require.

## Finish

### Finish refusal 1 (2026-12-13)

Reason: REFUSED conflict tools/items.py ds-carry-refusal: merge conflict in tools/items.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging tools/items.py CONFLICT (content): Merge conflict in tools/items.py Automatic merge failed; fix conflicts and then commit the result.
