---
type: task
title: 'DS2 REQUEST 23/40: untraced conditions 1/2, the a >= 113 ailment list, the add timer'
description: 'Trace what DS2 conditions 1 and 2 are (below the name table), which ailments REMOVE_CONDITION a >= 113 takes off (ovr24 0x608:0x4D), and the add timer b (ovr24+0x166F), then map them.'
status: draft
task_state: proposed
parent: ds2-request-conditions
priority: 6
size: M
depends_on: []
touches: [tools/spells.py, tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 REQUEST 23/40: untraced conditions

**Opened (agent, 2026-12-11):** [ds2-request-conditions](/tasks/ds2-request-conditions.md) mapped 11, 18, 19, 35, 37, 47, 69, 70, 71, 91 and 98 (`spells.DS2_SCRIPT_COND`). What stays TODO needs DSUN.EXE tracing first:

- ADD 1 (GPL 89 "hot soup") and 2 (GPL 122, 236): codes 1-4 are below DS2's condition name table (`DS2_CONDITION_FIRST` 5), so what they are is not known.
- REMOVE a >= 113 (GPL 165's 255): removes a fixed list (1, 19, 22, 23, 59, 61, ... at ovr24 0x608:0x4D), not read in full.
- The add's b argument (ovr24+0x166F, `[bp+0xc]` byte: < 0 charges, 0 none?) and DS2's real timers: the port guesses (until cured, a turn, an hour).

**Why:** these lines do nothing in the port; the hot-soup condition 1 is player-visible.

## Done when
Each listed use is mapped (or traced to have no IE equivalent), with `ds2_request_conditions` extended.
