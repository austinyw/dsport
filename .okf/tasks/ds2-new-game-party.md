---
type: task
title: 'DS2 build: DS2''s new-game party (import a DS1 party or make one)'
description: 'A DS2 new game starts with DS1''s pregen parties (gemrb/pregens/parties.txt) through the shared darksun GUIScripts. Find what DS2 itself offers (CHARSAVE.GFF pre-made party, CHARTRAN import of a DS1 party, chargen at DS2 levels) and give the DS2 game that start.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/pregens.py, tools/build_game.py, gemrb/GUIScripts/darksun]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: DS2's new-game party

**Opened (agent, 2026-12-03):** split from [ds2-start-new-game](/tasks/ds2-start-new-game.md).

Today `compile_game` writes DS1's five pregen parties into both games, and the DS2 game uses the same GameType `darksun` and the same Start.py / SetupGame.py, so a DS2 new game offers DS1's parties at DS1 levels. That is a stand-in.

## Do
- Find DS2's own new-game party: the install's `CHARSAVE.GFF` (a pre-made party?), `CHARTRAN.EXE` (DS1 party import), and the levels a new DS2 character starts at.
- Decide how the GUIScripts tell DS2 from DS1 if they must differ (a `game.yaml` / cfg flag read by Start.py, or a 2DA only the DS2 build writes, such as its own `dsparty.2da`), keeping DS1 unchanged.

## Done when
A DS2 new game starts with DS2's party (pre-made or imported), and the DS1 start is unchanged (DS1 party scenarios pass).
