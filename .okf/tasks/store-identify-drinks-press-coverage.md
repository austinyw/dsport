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
