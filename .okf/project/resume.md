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

Updated 2026-11-26 (late). A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: none (harness-dialog-resref committed)
Also added this session: tasks dialog-window-look (P3), skill-checks (P3), trigger-box-condition (P2, found by the stricter harness); gemrb-reference local doc/en section; working rule "native engine features first".

## Next step
Continue P2 in board order (`tools/okf_tasks.py --ready`): monsters-full-cre, no-text-talk-handlers, object-field-conditions, other-object-register, oversized-dialogs, pickup-triggers, plaintext-areas, rand-assignments, request-codes, semyon-offer-check, shops-to-sto, token-usage-review, travel-region-side-effects, trigger-box-condition. Check native GemRB features first (working rules).

## Questions for the user (batch, task `ds1-party-chargen`, needs-user)
1. Placeholder chargen now, or pregenerated parties?
2. DS1 races/classes and stat rolling as in DS1, or BG2-leaning?
3. Psionics at chargen now or in Phase 4?
5. Skill list for the darksun game type: BG2 thief skills, IWD2-style 3E list, or custom (task skill-checks)?
4. DS1 portraits or placeholders?

## Pitfalls seen this session
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
