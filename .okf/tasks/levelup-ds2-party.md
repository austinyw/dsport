---
type: task
title: 'Level-up: check DS2's default party levels up to DS2's cap'
description: 'The level-up scenarios cover DS1 (cap 9, pregen parties 1, 2, 3, 6). DS2 has its own cap (ds2-level-cap) and a default party at level 6-7 with 18 powers; nobody has levelled a DS2 PC through the window.'
status: draft
task_state: proposed
parent: rules-level-up-all-classes
priority: 4
size: S
depends_on: [rules-level-up-all-classes]
touches: [tests/scenarios, tools/levelup_scenarios.py]
tags: [rules, ds2, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T13:00:00Z
---

# Level-up: check DS2's default party levels up to DS2's cap

**Proposed (agent, 2026-12-11):** found while working [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md).

## Context
- `tools/levelup_scenarios.py` writes the DS1 scenarios with a fixed target level 9 (the check reads xplevel.2da column 9); DS2's xplevel.2da has its own cap.

## Do
- Parameterise the generator's target level, add a `ds2` scenario on DS2's default party, fix what fails.

## Justification
DS2 runs the same DSLevelUp code on other tables; a wrong DS2 table would only show in play.
