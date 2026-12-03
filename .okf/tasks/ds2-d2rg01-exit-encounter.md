---
type: task
title: 'DS2 travel: D2RG01 east exit back to D2RG32'
description: 'D2RG01 Exit0 (GPL 30@0x0184 -> D2RG32) opens its dialog S0304D5A, but the chosen transition''s LeaveAreaLUA never runs and object 3508''s NOORDERS encounter dialog S045D078 takes over; find why and prove the exit by scenario.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/ds2-teleport-regions.md]
touches: [tools/translate/dlgbuild.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel: D2RG01 east exit back to D2RG32

**Opened (agent, 2026-12-03):** from [ds2-teleport-regions](/tasks/ds2-teleport-regions.md), whose first session tried this route (details there, "Earlier try"). That task proved travel with D2RG32 -> D2RG3B instead (scenario `ds2_travel`).

## What is known
- Partial build `build_ds2.py ab 32 1` (add `3b` to keep `ds2_travel` runnable). Start D2RG01 at (5850,4224); Exit0 poly x 6048-6141, y 4080-4368.
- The first session walked into the exit with a `do` MoveToPoint: the exit dialog S0304D5A opened, transition 15 holds the LeaveAreaLUA, the harness reported "trace var mismatch" and S045D078 (object 3508's NOORDERS loop PN3508_1, GPL 45@0x0a46) opened next.
- A move into a travel region does not use it; a `click` on it does (DS1 `exit_side_effects`, DS2 `ds2_travel`). Retry with a click and `pre_globals` `PN3508_1 = 9` before digging into the encounter.

## Done when
A scenario walks D2RG01 -> D2RG32 by Exit0, or the task records why it cannot yet (with a follow-up task).
