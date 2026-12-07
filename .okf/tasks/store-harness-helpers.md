---
type: task
title: 'Store scenarios use the real buttons; drop the Harness* helpers from DSStore.py'
description: 'DSStore.py ships HarnessTrade, HarnessIdentify, HarnessDrink and HarnessInfo, test-only entry points the store scenarios call instead of pressing controls.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/store-identify-drinks-press-coverage.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
verify: [store_window, item_identify, algernon_identify, kel_identify, tavern_drinks_teaquetzl, tavern_rooms, store_services, tavern_drinks]
tags: [testing, store, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Store scenarios use the real buttons; drop the Harness* helpers from DSStore.py

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
`gemrb/GUIScripts/darksun/DSStore.py:634-665`. `item_identify.json` has no `press` step: it calls `GUISTORE.ShowService` and `GUISTORE.HarnessIdentify('DI02284')`. The four bugs in [store-ui-service-bugs](/tasks/store-ui-service-bugs.md) sat behind exactly the controls these helpers bypass.

## Approach
After [store-identify-drinks-press-coverage](/tasks/store-identify-drinks-press-coverage.md) gives the scenarios press steps: move every remaining caller to `press`/`click` steps, delete the helpers, and grep the other GUIScripts for test-only entry points (anything only `tests/` calls).

## Done when
No `Harness*` function is left in DSStore.py, `store_services`, `item_identify` and `tavern_drinks` pass, and each presses at least the tab and the action button it tests.

## Result (2026-12-06)
**Done:** `HarnessTrade`, `HarnessIdentify`, `HarnessDrink`, `HarnessRent` and `HarnessInfo` are gone from DSStore.py (only the lookups `Find`, `Selected` and `ShownServices` stay). `store_window`, `item_identify`, `algernon_identify`, `kel_identify`, `tavern_drinks_teaquetzl` and `tavern_rooms` now press the tab, the row and the action button. A `py` step uses `Find` to scroll the item into view and checks which row button it is. The `press` step gained `"right": true`, which posts a real right click, for the row's item info (`DSHarness.Press`, `harness.post_click`). store_window: with no gold the Buy button is disabled, so the scenario checks that and does not press it. Its timeout is now 90 s (the presses take 62 s; it timed out at 60). All 8 store scenarios pass. The grep for other test-only GUIScript entry points found `SelectPortrait` and `SetCharacterName` in DSCharGenScreens.py: filed as [chargen-harness-entry-points](/tasks/chargen-harness-entry-points.md).
