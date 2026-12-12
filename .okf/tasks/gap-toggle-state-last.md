---
type: task
title: 'DS1 translation gap: the last TOGGLE_STATE sites (5)'
description: 'REQUEST 5 on GPL 206''s engine-set gname[8], GPL 83''s NUMTONAME(lnum[0]) and the background copies of 1358 is still a TODO.'
status: draft
task_state: proposed
parent: gap-toggle-state-rest
priority: 7
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: the last TOGGLE_STATE sites

**Opened (agent, 2026-12-12):** from [gap-toggle-state-rest](/tasks/gap-toggle-state-rest.md), which took the group from 17 to 5 sites (toggled actors via `ChangeStat`, pictureless toggles as nothing; [Translator internals](/translation/translator-internals.md), "Toggled actors and pictureless toggles").

**Why:** each site is a visible state change (a lever, an obelisk socket, a walker's object) the port does not show.

## Context
- GPL 206@0x04b9/0x04e7/0x0576 (3 sites; scripts DS116, DS282, DS17): a creature walks to gname[8] (`GO gname[8], gname[6]`) and toggles it twice in a stage machine (`gnum[129]` bits). The handler is registered with `CREATE_INLOS_TRIGGER 1, 206, name(-116), 8` (MAS 3, GPL 90, GPL 107), so gname[8] is whatever the engine set when the trigger fired; find it in DSUN.EXE's INLOS dispatch (yuan-ti dsun-exe-reference "Trigger lists") first.
- GPL 83@0x006f (1 site; info points of 1341-1346 in D1RG03/07/0B/1A/1F/26): `REQUEST(5, NUMTONAME(lnum[0]))` after a `CALL_LOCAL` per obelisk piece (1347-1352) that sets lnum[0]; the walk does not keep the value. 1341 is placed once with two pictures (`doors.scenery_frames`), so once lnum[0] is static it becomes a scenery door like the others.
- GPL 104@0x0443 (script dialog S104664A): object 1358 has two pictures but three copies in D1RG2B, none an actor (drawn into the background), so neither the scenery door (placed once) nor the actor toggle applies.

## Approach
1. GPL 83: make `C.static` follow the `CALL_LOCAL`'s assignment of lnum[0] (or resolve per piece branch).
2. GPL 206: read what INLOS puts in gname[8]; if it is the seen object, the toggle targets that.
3. 1358: one scenery door per copy, or make the copies actors.

## Done when
`tools/todo_summary.py ds1` shows fewer TOGGLE_STATE sites (before/after in the Result line), a scenario covers the most common form, and `harness.py --all` passes.
