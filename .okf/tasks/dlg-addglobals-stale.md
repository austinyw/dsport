---
type: task
title: 'Dialogs: a test right after AddGlobals / GlobalSubGlobal reads the old value'
description: 'actions._addsub pops the target from the dialog env (a runtime value), but dlgbuild only treats SetGlobal/BitGlobal as writes, so the next state''s trigger reads the global before the queued AddGlobals has run.'
status: draft
task_state: done
parent: gap-cond-gnum-leftovers
priority: 3
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tests/scenarios/dlg_addglobals_stale.json, .okf/translation/dialog-translation.md]
verify: [dlg_addglobals_stale, dialog_self_move, dlg_token_reply]
tags: [translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Dialogs: stale reads after AddGlobals

**Opened (agent, 2026-12-11)** from [gap-cond-gnum-leftovers](/tasks/gap-cond-gnum-leftovers.md), found while reading the code, not yet seen in a run.

## What the code does
- `actions._addsub` (var-var `+=`/`-=`, from gap-cond-engine-gnum) emits `AddGlobals` / `GlobalSubGlobal` and pops the target from env, "a runtime value: later tests read the global".
- `dlgbuild._sets` matches only `(Set|Bit)Global("..."`, so `written`/`stale_writes` never list the AddGlobals target; and `plain/dsrc.immediate` is false for a transition holding AddGlobals (not all SetGlobal), so GemRB queues it behind BreakInstants().
- So a `Global(target, ..)` trigger in the next state is evaluated before the sum runs.

## Result

Notaku GPL 159@0131 and @0182 now test the total after the queued sum. dlg_addglobals_stale failed on main and passed here. Translation sites DS1 951 -> 951, DS2 3522 -> 3522. Arithmetic ordering fixes emitted code, no TODO group targeted.

## Check, then fix
Find a dialog where a var-var sum is tested in the next state (`grep -n AddGlobals work/ds1/src/dlg/*.d`, then the GPL), confirm with a scenario. Fix candidates: add AddGlobals/GlobalSubGlobal to `_sets` and make the target OPAQUE in dialogs (as `bit_set_actions` does with `unknown`), or put a state boundary between the sum and the test.
