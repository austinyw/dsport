---
type: task
title: 'DS2 travel: walking into an exit drops its dialog actions'
description: 'Walking into D2RG01 Exit0 (MoveToPoint) opens S0304D5A but transition 15''s actions (LeaveAreaLUA, gflag[83], gnum[22]) never run and object 3508''s encounter dialog S045D078 opens next; a click on the exit works. Find why and make walking in work, as in the original game.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/ds2-d2rg01-exit-encounter.md]
touches: [tools/translate, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 travel: walking into an exit drops its dialog actions

**Opened (agent, 2026-12-03):** from [ds2-d2rg01-exit-encounter](/tasks/ds2-d2rg01-exit-encounter.md). Its scenario `ds2_exit_d2rg01` clicks Exit0 and passes. The first try there walked in instead: a `do` MoveToPoint([6090.4224]) from (5850,4224) reached (6088,4230), dialog S0304D5A opened, `continue` chose transition 15, the harness reported "trace var mismatch" (its actions never ran) and S045D078 (object 3508's NOORDERS loop PN3508_1, GPL 45@0x0a46) opened next. With `PN3508_1 = 9` the exit script did not run at all.

In the original game the player walks onto exits, so a walk-in should work. Leads: how a walk-in reaches the GPL (the region's script vs InfoPoint::CheckTravel / Map::UseExit, which return early on CT_SELECTED / CT_GO_CLOSER), and whether the encounter dialog interrupts the exit dialog's actions.

## Done when
A scenario walks (not clicks) into a DS2 exit and travels, or the task records why GemRB cannot do it.
