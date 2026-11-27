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

Updated 2026-11-26 (parallel-worktrees). A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: none (parallel-worktrees committed)
All 30 scenarios pass (build/all_scen.txt). Cfgs now live in build/ (darksun-ds1.cfg); GUIScripts deploy to build/gui.
The old <gemrb>/GUIScripts/darksun copy is no longer used (left in place; the user may delete it).
Uncommitted and not ours: bg1_dialogue.jpg, dsun_dialogue.png.

## Next step
Continue P2 in board order (`okf_tasks.py --ready`). Two sessions may now run in separate worktrees
("Parallel sessions" in task-workflow.md).

## Questions for the user
None open.

## Pitfalls seen this session
- Bash heredocs on this shell collapse a doubled backslash to one even with a quoted 'EOF': a Python string `dsport\\build` became `dsport<backspace>uild` in .md files. Write Windows paths with Edit/Write.
- Don't write scratch files with relative `../` chains from a worktree: one level too many lands in the GemRB folder.
- A heredoc edit of a CRLF .py file rewrote every line ending and turned \0 into a NUL (formats.py, reverted): Edit tool only, as the rules say.
- Harness: a jump onto a ground pile can land outside its box; click the pile instead (opens it), then ChangeContainerItem(0, slot, 1).
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
- `hostile_turn` damage expects failed once (combat timing) and passed twice on rerun: a flake.
- `set_door` failed once in a full run (4/6, 19s) and passed alone: a timing flake, watch for it.
- A `*` in a 2DA whose default is `0` reads back as `0` with GTV_STR: write `-1` where a GUIScript tests for "no table".
- Three scenarios in a row once died 1s after launch (exit -1, no done event) during a full run and passed on rerun: rerun before investigating.
- A full build peaked at 10.8 GB once: memo hits must count against a budget (MAX_COPIES). Watch build memory after translator changes.
- A scenario next to an NPC with an in-sight greeting (TLnn = 2 after the area init) opens the greeting instead and freezes the talk's actions (trace var mismatch): start out of range and clear TLnn in globals.
