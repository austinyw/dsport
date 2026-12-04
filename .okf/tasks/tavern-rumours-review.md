---
type: task
title: 'Review the tavern drinks and rumour texts'
description: 'The user reads the first drink list and the eleven Gedron rumours and says whether tone, length and amount are right.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/tavern-drinks-rumors.md]
touches: [tools/translate/rumours.py]
tags: [shops, content, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Review the tavern drinks and rumour texts

## Goal
The user approves or corrects the new tavern content before more of it is written.

## Context
- All texts, prices and the rumour chance are in [Tavern drinks and rumours](/gameplay/tavern-drinks-rumours.md); the source is `tools/translate/rumours.py`.
- DS1 has no tavern you can enter, so Melkor, merchant of Gedron (`ST000233`) pours the drinks.

## User answer (2026-12-03)
"Looks great": Melkor as the keeper, the rumour tone and length, eleven per region, the drinks and prices all stay as they are.

## Questions for the user (answered above)
1. Is Melkor the right first "tavern keeper", or should drinks go elsewhere (another merchant, or a new keeper creature)?
2. Tone and length of the eleven rumours: right, too long, too plain? Should the keeper speak in first person (as now) or should rumours read as overheard talk?
3. How many rumours per region do you want (now 11)?
4. Drinks and prices (water 4, kank nectar 4, broy 3, spiced wine 8; rumour chance 50 % for water up to 100 % for the strongest): fine?

## Commands for the user (PowerShell)
Read the drinks, prices and all eleven rumours:
```
notepad "D:\Downloads\gemrb\dsport\.okf\gameplay\tavern-drinks-rumours.md"
```
Try it in game: the `tavern_drinks` scenario's setup (party in Gedron, D1RG1A, with gold), visible, then you play: talk to Melkor, pick Drinks, buy a few; Alt+F4 to close.
```
cd D:\Downloads\gemrb\dsport
.venv\Scripts\python.exe tools\harness.py tavern_drinks --manual
```

## Done when
The answers are recorded here and any text changes are filed or made in `rumours.py`.
