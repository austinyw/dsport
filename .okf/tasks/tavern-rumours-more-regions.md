---
type: task
title: 'Drinks and rumours in more DS1 places'
description: 'Add drink-pouring keepers and rumour sets for the other DS1 regions (Tyr, Draj, Teaquetzl, the caravans).'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/tavern-rumours-review.md]
touches: [tools/translate/rumours.py]
tags: [shops, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Drinks and rumours in more DS1 places

## Goal
Each DS1 region with a merchant gets a keeper who pours drinks and a rumour set about its own land, lore, goings-on and quest seeds.

## Context
- How it works and the first set (Gedron, Melkor): [Tavern drinks and rumours](/gameplay/tavern-drinks-rumours.md). Add an entry to `rumours.TAVERNS['ds1']` (merchant object id -> rumour DLG, drinks) and its texts to `RUMOURS`.
- DS1's merchants: `work/ds1/src/stores/ST*.yaml` (Jark, Kel, Maris, Melkor, Serf, the Bowyer, the Armor and Weapon Merchants). Wait for the user's review answers (tone, amount) first.

## Done when
At least two more regions have drinks and rumours, listed in the concept, and a scenario checks one of them.
