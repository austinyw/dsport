---
type: task
title: 'DS1 translation gap: conditions on a local set from RAND (24 sites)'
description: 'lnum[n] = RAND(k) followed by several tests on it (GPL 137@0x0aaf lnum[1] = RAND(30)) is untranslatable; split the RAND into exclusive RandomNum cases or set a random global and test that.'
status: draft
task_state: rejected
parent: gap-cond-engine-lnum
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: conditions on a local set from RAND

**Opened (agent, 2026-12-12):** from [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md), whose tally (`lnum[N] holds a value the engine computed`, 125 unique sites after it) has RAND as the largest feeder left: 24 sites, e.g. GPL 137@0x0aaf `lnum[1] = RAND(30)`.

## Justification
Each of these sites skips its body or assumes it true, so random events (encounters, loot, lines) always or never happen.

## Approach
1. See why the existing RAND paths (`rand_range` -> `SetGlobalRandom`, `rand_alternatives` forks) leave these OPAQUE: too wide to fork, or set in a script where the value is never written.
2. Where `SetGlobalRandom` already writes the global, translate the later test on the global (it is OPAQUE only to the static walk).
3. A scenario for one site.

## Rejected (user, 2026-12-12)
Combined into [gap-cond-get-status](/tasks/gap-cond-get-status.md): its 24 sites, approach and done-when are in that task's "Locals set from RAND" section.
