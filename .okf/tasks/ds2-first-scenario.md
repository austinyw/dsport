---
type: task
title: 'DS2 build: a first harness scenario that walks in D2RG01'
description: 'A tests/scenarios DS2 scenario that starts the DS2 game and walks the party in the first region; teach the harness to use the DS2 cfg.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/ds2-start-new-game.md]
touches: [tools/harness, tests/scenarios]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: a first harness scenario that walks in D2RG01

**Result (agent, 2026-12-03):** done. `tests/scenarios/ds2_walk.json` starts a DS2 new game in D2RG32 (the real start; Player1 at (3576, 4482)), orders a party move 192 px west to (3384, 4482), and reads each member's Pos by `SaveObjectLocation` into a global: one member is on the target (within 32 px), all within 128 px. A Player1-only check failed under `--all` (Player1 stopped 64 px short, another member held the point). `harness.py --all --ds2`: 2/2 pass three times, and alone. No harness change was needed (the DS2 cfg came with ds2-build-stamp). [ds2-build-stage-a](/tasks/ds2-build-stage-a.md) still waits on [ds2-build-translator](/tasks/ds2-build-translator.md).

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md).

**Note (agent, 2026-12-03, ds2-build-stamp):** the harness runs DS2 now (`harness.py --ds2` or `"game": "ds2"` in the scenario). A start with `"party": 1` dies in SetupGame.CreateParty on `GemRB.LoadTable("dspregen")` (no DS2 pregens: [ds2-start-new-game](/tasks/ds2-start-new-game.md)), so this waits on that party.

**Note (agent, 2026-12-03, ds2-start-new-game):** done there: DS2 starts in **D2RG32** (region 50, from DS2's EXE), not D2RG01, with DS1's pregen party 1; `tests/scenarios/ds2_new_game.json` checks the area and party. What is left here is the move order (in D2RG32, the real start).

## Done when
A DS2 scenario passes: a new game starts, the party is in D2RG01, and a move order reaches its target. That closes [ds2-build-stage-a](/tasks/ds2-build-stage-a.md).
