---
type: task
title: 'Rules: make sure the port is at least as deadly as DS1 (nothing softened by BG defaults)'
description: 'Check the port against the decision "deadlier than BG for careless players": monster HP, damage, attacks and saves as in DS1, and no BG softening (difficulty damage scaling, max HP at level 1, free healing, easy resting).'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/rules-ds-vs-bg2-audit.md]
touches: [tools/creatures.py, tools/rules.py, gemrb/override, tests/scenarios]
tags: [rules, combat, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Rules: make sure the port is at least as deadly as DS1 (nothing softened by BG defaults)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Do
- Compare a sample of monsters' built CRE stats with `monsters.json` and the bestiary; check GemRB settings that soften combat (difficulty level effects, `MaxHP` at level 1, rest healing, death on 0 HP).
- Fix differences or record why they stay; a scenario per fix.

## Done when
The concept lists each checked knob with its value and source, and differences are fixed or justified.
