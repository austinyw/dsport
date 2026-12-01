---
type: task
title: 'Store: every visit starts with nothing marked; Esc closes the store'
description: 'User report: opening the shop a second time still showed the items marked for buying in the first visit. Also found: Esc opened the pause menu over the store instead of closing it.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSStore.py, gemrb/GUIScripts/darksun/DSEscGuard.py, tests/scenarios/store_window.json, .okf/tasks/ultrawide.md]
tags: [store, ui]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T17:00:00Z
---

# Store: every visit starts with nothing marked; Esc closes the store

## Goal
A store visit never shows marks (rows picked to buy or sell) from an earlier visit.

**Result (2026-12-01):** `DSStore.OpenStoreWindow` clears all marks (stock and every party member's backpack) each time it runs, also when the window is still on screen (a second `StartStore` used to return early and keep them). `DSEscGuard` closes the store on Esc: the store window does not disable GAMEWIN, so the guard got the key before the Done button's `MakeEscape` and opened the pause menu over the store. **What the user saw was not a bug** (cleared up in chat, 2026-12-01): "the SELECTIONS go away"; the items "still there" were ones they had bought, in their backpack list. They believed they had no gold, but a new game starts with 100 (their log: gold 100 -> 99 -> 54). The gold check exists (`BuyPressed`, and the Buy button is disabled when the cost exceeds the party's gold); `store_window` now shows it (no gold: nothing bought).

## Context
- User (2026-12-01, manual play at 5120x1440, no gold): "if i open the shop twice, the items i had moved to buy were still there, so it needs to reset for each time its opened."
- Not reproduced through Done: marking rows and pressing Done, by handler and by real mouse clicks on the rows and the Done button, leaves nothing marked on the next visit (`CloseStoreWindow` already called `Unselect`). A mark is not saved with the store either (leave without `Unselect`, reopen: 0 marked). The one path found that kept marks is `OpenStoreWindow` running while the window is open.
- `store_window` now covers: second visit after Done has nothing marked; a second `OpenStoreWindow` over an open store clears a mark (fails without the fix); Esc closes the store and opens no pause menu (fails without the fix).
- [ultrawide](/tasks/ultrawide.md) closed here: the user confirmed the store window at 5120x1440 ("the shop works!", "looks good").

## Done when
`store_window` passes with the new checks and all scenarios pass (83/83).
