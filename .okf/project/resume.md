---
type: playbook
title: "Resume checkpoint"
description: "Where the last session stopped: current task, uncommitted work, next step, questions for the user. Read first at session start; update at every task boundary and before long steps."
status: draft
tags: [workflow, tasks, resume]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T03:00:00Z
---

# Resume checkpoint

Updated 2026-11-26 23:00. A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: none (object-field-conditions committed)
core.field_formula maps object-field conditions (id/status/allegiance/sex); field TODOs 1213 -> 554, the rest are on gname 8/12 (other-object-register). Scenario field_conditions.

## Next step
Continue P2 in board order (`tools/okf_tasks.py --ready`): other-object-register next (it also clears most remaining field TODOs), then oversized-dialogs, ...

## Questions for the user
None open.

## Pitfalls seen this session
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
- `hostile_turn` damage expects failed once (combat timing) and passed twice on rerun: a flake.
- `set_door` failed once in a full run (4/6, 19s) and passed alone: a timing flake, watch for it.
- A `*` in a 2DA whose default is `0` reads back as `0` with GTV_STR: write `-1` where a GUIScript tests for "no table".
