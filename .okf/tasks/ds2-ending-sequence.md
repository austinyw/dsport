---
type: task
title: 'DS2: play the ending after the fourth relic'
description: 'The fourth relic on the Temple of the Cosmos statues sets gnum[26] = 2048 and TN1318 (object 1318 NOORDERS, GPL 126@0x026a -> CALL_LOCAL 0x0432); check that this ending path is translated and runs (movie, end of game), and fix what is not.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ds2-temple-statues.md]
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios/]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: play the ending after the fourth relic

**Opened (agent, 2026-12-03):** from [ds2-temple-statues](/tasks/ds2-temple-statues.md).

## Context
- GPL 124@0x0351: when gnum[77] > 3 (the fourth relic) it sets gnum[26] = 2048, gbignum[3] = gname[9] + 2 and `CREATE_NOORDERS_TRIGGER(618, 126, name(-1318))`. The translated block sets `GN026`, the GB03 timers and `TN1318` (scenario `ds2_journal_end` checks TN1318).
- GPL 126@0x026a: when gname[9] > gbignum[3] and gnum[26] > 255 it calls 0x0432 (not read yet), else the gnum[26] COMPARE at 0x0290.
- D2RG4400.baf (GPL 124) has `CINEMATIC 3` (REQUEST 6) untranslated; `todo_rgn42.txt` has CINEMATIC 4. Which is the ending movie is not checked.
- The 2975/2976 CREATE_USE_TRIGGER TODOs in D2RG44/45 are not the statues (see [ds2-unplaced-use-triggers](/tasks/ds2-unplaced-use-triggers.md)).

## Done when
A scenario places the fourth relic and the ending GPL 126@0x0432 runs its translated actions (movie / end screen as DS2 does), or the task records why it can't.

**Update (agent, 2026-12-10, [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md)):** GPL 126@0x0432's 2048 branch (the four-relic ending, `(gnum[26] & 3584) == 2048`) now translates (`core._bit_test` handles `(v & k) == c` for any c within k): gnum[32] 0 -> 1, fade, `StartMovie("D2FLI5")` (5.FLI, track 41); gnum[32] 1 -> `TextScreen("D2CREDIT")` (REQUEST 19, .., 0, 1). Scenario `ds2_ending_movie` starts from GN026 = 2048 / TN1318 = 1. What remains here: the 512 / 1024 branches and a run from the real fourth relic.
