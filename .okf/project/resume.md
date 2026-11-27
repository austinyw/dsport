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

Updated 2026-11-26 22:50. A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: pickup-triggers (in progress, uncommitted)
Built; new scenarios pickup_pile and pickup_given pass; concept note written (item-conversion "Items on the
ground"). New task parallel-worktrees written (depends on this one).

## Next step
Full scenario run (`for s in tests/scenarios/*.json; harness.py ...` > build/all_scen.txt); if all pass: Result
line + task_state done in .okf/tasks/pickup-triggers.md, regenerate the board, commit (one commit: code,
scenarios, concept, both task files). Then parallel-worktrees in a new session.

## Questions for the user
None open.

## Pitfalls seen this session
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
- `hostile_turn` damage expects failed once (combat timing) and passed twice on rerun: a flake.
- `set_door` failed once in a full run (4/6, 19s) and passed alone: a timing flake, watch for it.
- A `*` in a 2DA whose default is `0` reads back as `0` with GTV_STR: write `-1` where a GUIScript tests for "no table".
- Three scenarios in a row once died 1s after launch (exit -1, no done event) during a full run and passed on rerun: rerun before investigating.
- A full build peaked at 10.8 GB once: memo hits must count against a budget (MAX_COPIES). Watch build memory after translator changes.
- A scenario next to an NPC with an in-sight greeting (TLnn = 2 after the area init) opens the greeting instead and freezes the talk's actions (trace var mismatch): start out of range and clear TLnn in globals.
