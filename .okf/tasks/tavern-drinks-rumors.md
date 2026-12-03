---
type: task
title: 'Taverns: buy drinks and hear rumors (BG2 drinks screen)'
description: 'Net new: talk to a tavern keeper, pay for drinks and get rumors in return: the nearby land, lore, random goings-on and quest seeds.'
status: draft
task_state: in-progress
priority: 5
size: L
depends_on: [/tasks/store-service-screens.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, tools/storeui.py, tools/translate/stores.py, tests/scenarios/tavern_drinks.json]
tags: [shops, ui, content]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Taverns: buy drinks and hear rumors (BG2 drinks screen)

## Goal
At a tavern keeper the player buys drinks and each drink may bring a rumor, as in BG2 (`bg2drinks.PNG`), in Dark Sun look.

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- The user: rumors are "references to the nearby land, lore, random goings-on, and quest seeds".
- DS1 has no such screen: the tavern keepers, the drink list and every rumor text are new content. [Setting content as is](/ideas/setting-content-as-is.md) and the journal tasks say how new text is kept apart from converted text; check them first.

## Approach
1. Survey DS1 for tavern keepers and inn-like places (dialogs that sell drink or talk rumors already).
2. Drinks screen in `DSStore` (drink list with prices, the rumor text area), drinks and rumor chance per STO.
3. Rumor texts: write a first set per region from the game's own dialog and quest facts (land, lore, goings-on, seeds for quests that exist); list them in a concept so the user can review the writing. A real choice about tone or amount goes to the user as its own `needs-user` task.
4. Scenario: buy a drink, gold drops, a rumor shows.

## Done when
At least one DS1 tavern sells drinks with rumors, the texts are listed for the user's review, scenarios pass.
