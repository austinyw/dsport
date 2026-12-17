---
type: task
title: 'DS2: decode REQUEST 19 (GAME_OVER) in the ovr35 dispatcher'
description: 'Find what DSUN.EXE does for GAME_OVER, especially the won ending REQUEST(19, who, 0, 1): credit cards, main menu, or quit to DOS.'
status: draft
task_state: done
parent: ds2-ending-after-credits
priority: 6
size: S
touches: [.okf/reference/ds2-request-codes.md, .okf/tasks/ds2-ending-after-credits.md]
verify_none: static EXE analysis written into a reference page and a task Context; no game, tool or scenario changed
tags: [ds2, reverse-engineering]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: decode REQUEST 19 (GAME_OVER)

**Opened (agent, 2026-12-12):** from [ds2-ending-after-credits](/tasks/ds2-ending-after-credits.md).

## Context
- The dispatcher is at overlay 35 + 0x165 (file 0x8BF25), jump table `cs:0x6C7 + 2*(code-1)` ([DS2 REQUEST codes](/reference/ds2-request-codes.md)); case 19 is not decoded there or in [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md).
- GPL 126@0x0650 calls `REQUEST(19, gname[8], 0, 1)` the tick after `5.FLI` (the animated credits). Deaths use `who, 0, 0` / `who, 3, 0`.

## Justification
The user must decide whether the port shows the D2CREDIT cards after 5.FLI and whether it returns to the main menu; knowing what the original does (does arg b = 1 show the RESOURCE.GFF credit cards BMP 11166-11174? does it exit to the menu or to DOS?) makes that an informed choice.

## Done when
Case 19's arms (a = 0/3, b = 0/1) are described in the reference's table with offsets, and the parent task's Context is updated.

## Result
**Result (2026-12-12):** decoded and written up as row 19 of [DS2 REQUEST codes](/reference/ds2-request-codes.md). Case 19 only sets flags. Game over [13FB] = 1, [4458] = a, and [0690] = (b == 1). The resident main loop then acts on them. b = 1 (the won ending) opens the in-game SAVE dialog (ovr23 entry +0x15). Then it, or a death (b = 0, a = 0/3) directly, tears down the world, copies DARKSAVE.GFF over DARKRUN.GFF and returns to the main menu (ovr25+0x37B). Neither path quits to DOS. The nine D2CREDIT cards (BMP 11166-11174) are not shown here: overlay 18's FLI player shows them after FLI 5. So the original also shows credits twice (5.FLI, then the cards). The parent's Context has been updated with this.
