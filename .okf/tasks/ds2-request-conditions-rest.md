---
type: task
title: 'DS2 REQUEST 23/24/40: the conditions left unmapped'
description: 'Map the DS2 script conditions ds2-request-conditions left as TODO: codes 1/2 (below the name table), 11 Blinking, 19 Burning, 47 Immune to Missiles, 98 Strength, 26 Detect Traps (HAS_CONDITION), REMOVE_CONDITION a >= 113 (fixed ailment list), and the add timer b.'
status: draft
task_state: proposed
parent: ds2-request-conditions
priority: 6
size: M
depends_on: []
touches: [tools/spells.py, tools/translate/actions.py, tools/translate/core.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 REQUEST 23/24/40: the rest

**Opened (agent, 2026-12-11):** [ds2-request-conditions](/tasks/ds2-request-conditions.md) mapped 18, 35, 37, 69, 70, 71 and 91 (`spells.DS2_SCRIPT_COND`). These script uses stay TODO lines:

- ADD 1 and 19 (GPL 89 "hot soup"), 19 (GPL 184), 2 (GPL 122, 236): codes 1-4 are below DS2's condition name table (`DS2_CONDITION_FIRST` 5), so what 1 and 2 are is not traced; 19 Burning has no lasting port effect (MONS deals its 1d10 once).
- ADD 47 Immune to Missiles and 11 Blinking with b = 1 (GPL 164).
- ADD 98 Strength (GPL 184, the tome).
- HAS 26 Detect Traps (GPL 9, 137): no IE state; what puts 26 on is not traced.
- REMOVE 19 (GPL 162, 165), 255 (GPL 165): a >= 113 removes a fixed list (1, 19, 22, 23, 59, 61, ... at ovr24 0x608:0x4D), not read in full.
- The add's b argument (ovr24+0x166F, `[bp+0xc]` byte: < 0 charges, 0 none?) and DS2's real timers: the port guesses (until cured / a turn).

**Why:** these lines do nothing in the port; the tome (GPL 184) and the hot-soup burn are player-visible.

## Done when
Each listed use is mapped or written down as having no IE equivalent, with the scenario extended.
