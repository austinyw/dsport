---
type: task
title: 'Store scenarios: add UI press coverage and negative checks to item_identify and tavern_drinks'
description: 'item_identify.json and tavern_drinks.json call GUISTORE functions directly with zero press steps and no negative/edge-case checks.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/item_identify.json, tests/scenarios/tavern_drinks.json]
verify: [item_identify, tavern_drinks]
tags: [testing, store, audit]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# Store scenarios: add UI press coverage and negative checks to item_identify and tavern_drinks

## Goal
Strengthen `tests/scenarios/item_identify.json` (`c040194`) and `tests/scenarios/tavern_drinks.json` (`846bc37`, `705ea6f`) so they test the actual UI controls and failure/edge paths instead of only calling Python helpers.

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).
- Both scenarios call `GUISTORE.ShowService(...)`, `GUISTORE.HarnessIdentify(...)`, and `GUISTORE.HarnessDrink(...)` directly with zero `press` steps (unlike `store_services.json`, which does press service buttons).
- Neither scenario tests negative or boundary cases:
  - `item_identify.json`: insufficient gold (Identify button stays disabled and gold/flags do not change), and switching tabs or closing while an item is marked.
  - `tavern_drinks.json`: drunk cap (`IE_INTOXICATION > 80` refuses alcoholic drinks without taking gold), insufficient gold, and 0-strength drink (Water: no intoxication increase, still served when drunk).

## Approach
- Switch service tabs (`Identify`, `Drinks`) and confirm actions via `press` steps in both scenarios.
- Add negative/edge checks for insufficient gold, drunk refusal, and 0-strength drinks.

## Done when
- `item_identify` and `tavern_drinks` exercise real button presses and pass with the added negative/edge checks.

## Depends on
- None

## Result
- 2026-12-05: both scenarios now press the service tab, the item/drink row and Identify / Drink / Done; item_identify adds insufficient gold (Identify disabled, handler changes nothing), tab switch and Done while marked (mark dropped, no gold/flag change); tavern_drinks adds drunk refusal (no gold taken), water served when drunk (no intoxication), insufficient gold (Drink disabled). Both pass.
- 2026-12-05 (attempt 2): the scenario work reached main in merge `e458de6`, but the task stayed `open` because finish then refused on the missing `verify:` line (since added in `c9511bd`) and a flaky `range_click_owner`. No code change this attempt: rebuilt and reran `harness.py --all` on the branch to give the suite gate a receipt.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: store-identify-drinks-press-coverage: ds1: flaky (passed only on rerun): range_click_owner store-identify-drinks-press-coverage: merge refused (nothing merged), the suite gate (finish-suite-gate): task store-identify-drinks-press-coverage has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `tools/harness.py item_identify` and `tools/harness.py tavern_drinks` and both ended "PASS … end: steps done", and their event logs show real driver clicks on the Identify/Drinks tabs, item and drink rows, and the Identify, Drink and Done buttons, plus the insufficient-gold, drunk-refusal, water and tab-switch/Done-while-marked checks.
- check-scenarios: pass - Every action goes through a `press` step that the event log records as a driver click; the disabled-button checks read the control's flag and then call the handler to show nothing changed, and every expect checks gold, intoxication or identified flags after a press rather than a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows every old assertion (900 gold, axe identified, real name in panel, 92 gold, +25 intoxication, rumour) kept in the press-driven steps, and the only relaxed value is the whole-run timeout (60 to 90 s) to fit the added steps.
- check-todo-delta: n/a - This is a scenario-only testing task with no translator or script-patch changes.
- check-followups: pass - The branch files no new task in `.okf/tasks/`; the index diff only moves the existing `store-harness-helpers` from Blocked to Ready because this task is done.
