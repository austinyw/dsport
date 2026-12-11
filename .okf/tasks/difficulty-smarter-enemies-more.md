---
type: task
title: 'Difficulty: more of Hard and Hideous from smarter enemies'
description: 'The user wants the higher levels to be harder mainly through smarter enemy behaviour, not more HP. Propose further DSCOMBAT tactics beyond the six of difficulty-tactical-ai-build, each with its GemRB route and level, for the user to pick.'
status: draft
task_state: open
priority: 4
size: M
parent: difficulty-tactical-ai-build
depends_on: [/tasks/difficulty-tactical-ai-build.md]
touches: [.okf/tasks/difficulty-smarter-enemies-more.md]
tags: [difficulty, ai, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Difficulty: more of Hard and Hideous from smarter enemies

## Why
User (2026-12-11): "I want more of the difficulty to come from smarter enemies in later difficulties rather than just HP
sponge." The enemy HP and accuracy values stay as they are (`tools/difficulty.py` `LEVELS`, confirmed the same day), so
any further difficulty goes into behaviour.

[difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md) already gates six tactics in `DSCOMBAT` (focus the
wounded and casters keep their distance on Hard and Hideous; the other four, retreat included, on Hideous only).

## Do
- Read what the six do today and what `DSCOMBAT` can already see (triggers GemRB offers: `HPPercentLT`, `See`,
  `NearestEnemyOf`, `Class`, `StateCheck`, spell and item checks, `Range`).
- Propose more tactics in the proposal format (name, description, justification, GemRB route, level: Hard and Hideous or
  Hideous only), for example: target the party's caster or healer first, use healing items/spells on a hurt ally,
  coordinated pulls (wait out of sight until the party comes), flank instead of queueing in a corridor, interrupt casters,
  pick spells by the target's saves, avoid friendly fire with area spells, morale (break and regroup) at Hard.
  Say for each whether DS1 or DS2 (or the 2e books) show it, or whether it is a new port behaviour.
- Set needs-user with the list; the user picks; the build is a follow-up task.
- Note for the build: `bout_pacing` and the AI scenarios must keep passing at Balanced (behaviour there unchanged).

## Done when
The list is in this task and the user has picked; a build task exists for the picked tactics.
