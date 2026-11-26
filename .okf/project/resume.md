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

Updated 2026-11-26. A new session reads this file before anything else and continues from **Next step**; it then keeps the file current (rewrite it, don't append) at each task boundary and before each build or full scenario run. Why: a session resumed after a long pause re-reads its whole context uncached; a fresh session that starts here costs a few small files.

## Mode
Working the P2 tasks in board order (`.venv/Scripts/python.exe tools/okf_tasks.py --ready`), inline, one commit per task, until user input is needed. Ask the questions below in one batch at the end.

## Current task: `fight-combat-start` (in progress, uncommitted, all 21 scenarios pass)
Uncommitted files: `tools/actors.py`, `tools/build_game.py`, `tools/ie/formats.py`, `tools/translate/bafbuild.py`, `tests/scenarios/hostile_turn.json`, new `gemrb/baf/DSCOMBAT.baf`, new `tools/translate/instances.py`.

Done:
- `gemrb/baf/DSCOMBAT.baf`: generic AI `See(NearestEnemyOf(Myself))` -> `Attack(...)`; CRE default script slot 0x268 (`make_cre(default_script=)`, not on door leaves); `build_game.py` compiles `gemrb/baf/`.
- CRE attacks per round at 0x53 (was 0: hostile creatures never swung): `make_cre(attacks=)` from the number of DS natural attacks, min 1, max 5.
- `bafbuild.dispatch_guard`: INLOS/NOTINLOS blocks also need `CombatCounter(0)` and `!Allegiance(Myself,ENEMY)` (DS runs sight scripts outside a fight only; otherwise the handler restarted its dialog).
- Multi-instance objects (found here, deserves its own task file `name-wide-object-actions`, done in the same commit): DS addresses every object with a name; 80 objects are placed more than once (519 actors). `actors.add_to_area` names the k-th copy `DS<oid>_<k>` (ARE actor flag 8 AF_NAME_OVERRIDE, name at 0x0); `translate/instances.py` repeats each action whose first argument is "DS<oid>" per copy (+74,585 lines, mostly object 98 hostility in large dialogs). Not handled: single-line `DO ~...~`, triggers (first copy only), CLONEd copies.
- `hostile_turn` now also expects `CombatCounterGT(0)` and `HPPercentLT(Player1,100)`.

## Next step
1. Docs: `.okf/gameplay/allegiance-hostility.md` (DSCOMBAT, attacks per round, sight guard), `.okf/translation/object-triggers.md` (sight guard, instance names), `.okf/conversion/actor-conversion.md` (0x53, 0x268, instance names); new task file `.okf/tasks/name-wide-object-actions.md` (done); set `fight-combat-start` done with a Result line (FIGHT itself still maps to `Enemy()` on the speaker; the AI does the rest). Regenerate the board, validate OKF, commit both tasks in one commit (say so in the message).
2. Continue P2 in board order: harness-dialog-resref, monsters-full-cre, no-text-talk-handlers, object-field-conditions, other-object-register, oversized-dialogs, pickup-triggers, plaintext-areas, rand-assignments, request-codes, semyon-offer-check, shops-to-sto, token-usage-review, travel-region-side-effects.

## Questions for the user (batch, task `ds1-party-chargen`, needs-user)
1. Placeholder chargen now, or pregenerated parties?
2. DS1 races/classes and stat rolling as in DS1, or BG2-leaning?
3. Psionics at chargen now or in Phase 4?
4. DS1 portraits or placeholders?

## Pitfalls seen this session
- Editing Python through a bash heredoc turned `b'\0'` into a NUL byte (twice): use Edit/Write for `.py` files, or fix with a script file.
