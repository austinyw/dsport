---
type: task
title: 'Dialog portrait gaps: user review'
description: 'List every dialog speaker that DS gives no portrait, with a screenshot each, so the user can pick a new portrait or reuse an existing one.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/dialog-speaker-portraits.md, /tasks/talk-range-guards.md, /tasks/script-dialog-portraits.md]
touches: [tools/portrait_gaps.py, tools/actors.py, tools/build_game.py, tests/scenarios/]
tags: [dialog, portraits, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog portrait gaps: user review

## Goal
User (2026-11-27): "we'll make a portrait for all the ones missing one or reuse a different one". The user reviews each one.

Progress (2026-11-27): `tools/portrait_gaps.py` lists them (after a build: build_game writes `work/ds1/src/todo/portraits.json`). Every talk speaker with a CRE gets a DS portrait except the Serf (66, D1RG26) and the Announcer (91, D1RG12). Both are translator gaps, not missing art: their talk is cut to the single line "You are too far away to talk to ..." by an untranslated `RANGE > n` guard assumed true, and DS shows portraits 26-28 / 93, 119 further on ([Talk range guards](/tasks/talk-range-guards.md)). oid 254's G1970566 ("We refuse to speak to you", `(gflag[694] || gflag[697]) == 1` assumed true) is the same kind of cut, but 254 has no CRE. 8 talk speakers are placed nowhere (no CRE). 146 of 968 script-started dialogs show a DS portrait, but in GemRB their speaker is Player1 ([Script dialog portraits](/tasks/script-dialog-portraits.md)); the other 822 show no face in DS (narration). Paused until those two tasks are done: then rerun the tool, and only what is still listed goes to the user.

Result (2026-11-28): nothing for the user to review. After talk-range-guards and script-dialog-portraits the tool lists one talk speaker without a portrait, the Outcast (39), and that is a translator gap too: its talk G2010001 is not built (TOO BIG since talk-range-guards), while DS gives it PORT 96 ([Outcast dialog explosion](/tasks/outcast-dialog-explosion.md)). Script dialogs: 152 of 890 show their DS portrait through a D1NAR owner, 738 none. `tools/portrait_gaps.py` now marks unbuilt dialogs (NOT BUILT, from todo_rgn*.txt) and describes the D1NAR owners. No portrait table or new art is needed; rerun the tool after a build to check for new gaps.

## Context
- From [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md) (2026-11-27): 159 of 169 talk speakers get a DS portrait.

## Approach
- After the dependencies: rerun `tools/portrait_gaps.py`; for what remains, give the user a review page: one row per speaker with a harness screenshot of the talk and a column for the choice (a PORT id to reuse, or "new").
- Record the choices in a committed table the build reads (portrait per speaker); the "new" ones become a portrait-art task.
- Set `task_state: needs-user` while the user fills it in. If nothing remains, close the task with that result.

## Done when
The review list exists and the user's choices are applied (a scenario shot shows a reused portrait), or the tool lists no gap; all scenarios pass.

## Depends on
- [Dialog speaker portraits](/tasks/dialog-speaker-portraits.md)
- [Talk range guards](/tasks/talk-range-guards.md)
- [Script dialog portraits](/tasks/script-dialog-portraits.md)
