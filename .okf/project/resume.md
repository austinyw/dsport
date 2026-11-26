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

Updated 2026-11-26 14:20. A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: none (creature-equipment committed)
Also this session: chargen answers recorded and split into tasks (ds-rule-tables, ds-proficiencies-skills, ds-portraits, ds1-party-chargen = five pregen parties of four, ds-chargen-ui); D1RG04 load crash fixed (zero-size exit); new working rule: never modify GemRB.

## Next step
Continue P2 in board order (`tools/okf_tasks.py --ready`): ds-portraits, ds-rule-tables, then no-text-talk-handlers, object-field-conditions, other-object-register, ... Check native GemRB features first (working rules).

## Questions for the user
None open.

## Pitfalls seen this session
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
