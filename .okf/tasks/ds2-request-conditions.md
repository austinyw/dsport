---
type: task
title: 'DS2 REQUEST 23/24/40: add, test and remove conditions'
description: 'REQUEST 23 (ADD_CONDITION), 24 (HAS_CONDITION) and 40 (REMOVE_CONDITION) put, test and clear a DS2 condition (35 Afraid, 69 Paralyzed, 70 Petrified, 91 Slowed, ...) on objects; map them onto the condition effects spells.py already builds.'
status: draft
task_state: proposed
parent: ds2-request-codes-rest
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/spells.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 REQUEST 23/24/40: conditions

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md), which named the codes ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). REQUEST 23 has 19 todo lines (e.g. GPL 322: condition 35 Afraid on object 363, then FLEE). 24 is a query (GPL 99 tests 69 Paralyzed, 70 Petrified, 91 Slowed). 40 has 4 lines (GPL 99 removes those; a >= 113 removes a fixed list of ailments). Condition codes index DS2's condition table (`spells.ds2_condition_name`).

## Leads
- spells.py already turns DS2 conditions into effect opcodes for SPLs (task ds2-spell-effects). A small SPL per condition the scripts use (`ApplySpellRES`) would do 23; 40 could apply a cure SPL (an opcode removing that state), and 24 could be a state trigger (`StateCheck`) where the condition has an IE state.

## Done when
The conditions the scripts add, test and remove are mapped, with a scenario.
