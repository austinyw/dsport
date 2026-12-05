---
type: task
title: 'DS2: ds2_journal_end fails on a DT trace mismatch for S124BBDB'
description: 'All 28 expects of ds2_journal_end pass on the full DS2 build, but the run fails because the last dialog choice (S124BBDB [1], after the fourth relic) does not show its DT trace value; L124N01 goes 1 -> 17.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/translate, tests/scenarios/ds2_journal_end.json]
tags: [ds2, harness, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T11:30:00-05:00
---

# DS2: ds2_journal_end fails on a DT trace mismatch

**Opened (agent, 2026-12-04):** from [ds2-main-build-baseline](/tasks/ds2-main-build-baseline.md).

## Context
- First full DS2 baseline (2026-12-04): `ds2_journal_end` "expects 28/28" but FAIL, in both runs: `1 choice(s) where the DT trace variable did not match`.
- The three `S124BBDC` choices (relics 1 to 3) trace fine. The fourth relic's `S124BBDB s0 [1]` (starts the ending, TN1318) reports `L124N01 1->17   (trace var mismatch!)`: `DTS124BBDB` never reached the expected value before the run ended (`DSHarness.CheckEffects(final=True)`).
- Possible causes: the ending's actions stop the queue before the trace write runs, the trace write is missing from that transition in the built dialog, or the DT write is ordered after an action that ends the game. Compare the built S124BBDB transition 1 with S124BBDC.

## Done when
`ds2_journal_end` passes on a full `build_ds2.py ab` build, with the trace check kept (fix the build or the harness, not the check).

## Result (2026-12-05)
- Cause: the scenario, not the build. Each statue's USEWITH handler starts its own copy of the narration (same text, same transitions, its own `PW<hash>` call var): statue 3093 (D2RG440A) `S124BBDC` / `S124BBDB` (4th relic), 3094 (D2RG440B) `S124BBDE` / `S124BBDD`, 3095 (D2RG440C) `S124BBE0` / `S124BBDF`, 3096 (D2RG440D) `S124BBE2` / `S124BBE1`. The scenario places the 4th relic at 3096, so the engine opened `S124BBE1`; the step named `S124BBDB`, whose `DTS124BBDB` stays 0. Seen with `harness.py --record` (`dialog S124BBE1 opened`) and a diagnostic copy expecting `DTS124BBDB` = 0/1/2 (only 0 held).
- Relics 2 and 3 passed by accident: they were named `S124BBDC`, and `DTS124BBDC` was still 1 from relic 1, so `CheckEffects` matched a stale value. Follow-up: [harness-dt-trace-stale-value](/tasks/harness-dt-trace-stale-value.md).
- Fix: `tests/scenarios/ds2_journal_end.json` names `S124BBDC`, `S124BBDE`, `S124BBE0`, `S124BBE1`. The run passes 28/28 with every choice traced (4th: `S124BBE1 s0 [1]`, L124N01 1->18; the `L124N01` loop of `PW<hash>` then counts it down, 30000 XP per step). No change to tools/translate.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The "Done when" requires `ds2_journal_end` to pass on a full DS2 build, and it failed in both of my runs and in the author's parallel run. The failing check is not the trace check: the `until Global("JQD2TMP1","GLOBAL",1)` wait (timeout 5000) after entering D2RG44 runs out, and then "the temple added its quest" fails. The author must find out why the temple's quest global is not set within the wait. It may be a real area-script problem, or the wait may be too short under load; either way, the cause has to be fixed and shown, not hidden by loosening the wait without a reason. They must then show passing runs of the scenario, or else record the flake as a separate tracked task with evidence and get the "Done when" reworded.

- check-done-when: fail - I ran `harness.py ds2_journal_end --ds2` twice on this branch's build (`build/verify-je.txt`, `build/verify-je2.txt`) and both runs exited 1 with "FAIL expects 27/28 … UNTIL timeout: Global("JQD2TMP1","GLOBAL",1) / expect FAIL the temple added its quest". The author's own `all-ds2.txt` also shows a FAIL in the parallel run before a pass on rerun, so the scenario does not reliably pass even though the trace check now does (`S124BBE1 s0 [1]`, L124N01 1->18, no mismatch).
- check-scenarios: pass - The only change renames the `dialog` steps to the dialogs the engine really opens (`S124BBDE`, `S124BBE0`, `S124BBE1`), and my run shows those pages opened by the statue handlers, with the DT trace confirmed by the choice taken rather than by a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only three `"dialog"` values changed; no expect, wait or timeout was removed or loosened.
- check-todo-delta: n/a - No translator or patch code changed (no `tools/translate` diff), only a scenario and docs.
- check-followups: pass - The new `harness-dt-trace-stale-value.md` covers a harness weakness (a stale DT value can pass the trace check), which is separate scope from this task's "Done when".
