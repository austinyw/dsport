---
type: task
title: 'DS2 build: start a new DS2 game in the first region'
description: 'A DS2 GameType or Start.py path that starts a new game, with a party, in D2RG01 at the place DS2 starts, from the DS2 build.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/ds2-build-stage-b.md]
touches: [tools/build_ds2.py, gemrb/GUIScripts/darksun]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: start a new DS2 game in the first region

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md).

## Do
- Find DS2's new-game start region and position in the DS2 EXE, the way DS1's START_REGION/START_PX came from DSUN.EXE (DS:117E/1180). Today `build_ds2.py` uses region 0x01 at its entry, which is a guess.
- Decide how GUIScripts tell the DS2 game from DS1 (the same GameType darksun with a cfg or game.yaml flag, or its own GameType) without changing DS1 behaviour, and which party a new game starts with (DS2 imports a DS1 party or makes one).

## Done when
GemRB with the DS2 test cfg starts a new game in D2RG01 with a party (GemRB.log shows the area loaded).
