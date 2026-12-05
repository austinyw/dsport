---
type: task
title: 'DS2: ds2_journal_end fails on a DT trace mismatch for S124BBDB'
description: 'All 28 expects of ds2_journal_end pass on the full DS2 build, but the run fails because the last dialog choice (S124BBDB [1], after the fourth relic) does not show its DT trace value; L124N01 goes 1 -> 17.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/translate, tests/scenarios/ds2_journal_end.json]
tags: [ds2, harness, dialog]
verify: [ds2_journal_end]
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

## Fix for verifier fail 1 (2026-12-05)
- The `JQD2TMP1` wait (5 s, wall clock) is too short for a loaded machine; the entry itself is always added. Evidence from the five archived runs (`build/harness/runs/*-ds2_journal_end`, t in ms after start):
  - Passing runs 041942 / 044353: `JQD2TMP1` held 2.2 / 2.4 s after D2RG44 loaded; `JQD2END1` held 0.6 s after `SPRITE_IS_DEADDS3` was set.
  - Failing runs 043101 (parallel `--all`), 044936 and 045330 (the verifier's, while other workers built): the 5 s until timed out (7-9 s by the harness's clock), and the next `JQD2END1` until, which waits on the same BALDUR script and the same `DS_AREA` = 1068, also took 6.2 / 8.7 / 6.6 s, which would have failed a 5 s timeout too. In all three the next journal check (step "the Urn quest stays open") lists "The Temple of the Cosmos" in the quest section, so the block fired, only late.
  - The GemRB logs from area load to the SPRITE set are the same in a passing and a failing run (the same 4x `PlaySound(d2s074)`, `d2s221` and one death, no dialog or error); BALDUR's actions are all instant (AddJournalEntry, SetGlobal, IncrementGlobal, SetQuestDone, Continue), so nothing in the global script blocks it. Both BALDUR waits slow down together, so the game simply runs slower right after the big temple load under load (scripts run on game ticks, the until timeout is wall clock).
- Fix: that wait now has the 30 s timeout the `JQD2END1` wait already had (scenario-format.md, "`until` timeouts are wall-clock": size for a loaded machine, 3-4x the measured time). The expect after it is unchanged.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The "Done when" requires `ds2_journal_end` to pass on a full DS2 build, and it failed in both of my runs and in the author's parallel run. The failing check is not the trace check: the `until Global("JQD2TMP1","GLOBAL",1)` wait (timeout 5000) after entering D2RG44 runs out, and then "the temple added its quest" fails. The author must find out why the temple's quest global is not set within the wait. It may be a real area-script problem, or the wait may be too short under load; either way, the cause has to be fixed and shown, not hidden by loosening the wait without a reason. They must then show passing runs of the scenario, or else record the flake as a separate tracked task with evidence and get the "Done when" reworded.

- check-done-when: fail - I ran `harness.py ds2_journal_end --ds2` twice on this branch's build (`build/verify-je.txt`, `build/verify-je2.txt`) and both runs exited 1 with "FAIL expects 27/28 … UNTIL timeout: Global("JQD2TMP1","GLOBAL",1) / expect FAIL the temple added its quest". The author's own `all-ds2.txt` also shows a FAIL in the parallel run before a pass on rerun, so the scenario does not reliably pass even though the trace check now does (`S124BBE1 s0 [1]`, L124N01 1->18, no mismatch).
- check-scenarios: pass - The only change renames the `dialog` steps to the dialogs the engine really opens (`S124BBDE`, `S124BBE0`, `S124BBE1`), and my run shows those pages opened by the statue handlers, with the DT trace confirmed by the choice taken rather than by a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only three `"dialog"` values changed; no expect, wait or timeout was removed or loosened.
- check-todo-delta: n/a - No translator or patch code changed (no `tools/translate` diff), only a scenario and docs.
- check-followups: pass - The new `harness-dt-trace-stale-value.md` covers a harness weakness (a stale DT value can pass the trace check), which is separate scope from this task's "Done when".

### Verifier fail 2 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: ds2-journal-end-trace-mismatch: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds2-journal-end-trace-mismatch has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `harness.py ds2_journal_end --ds2` three times on this branch's DS2 build (the harness refuses stale builds) and all three passed "expects 28/28" with no trace mismatch (`build/vf2-je1..3.txt`; the 4th relic shows `[S124BBE1 s0] … [1] (end) vars: L124N01 1->18`), and the parallel `--all --ds2 -j4 --retry 0` run ended "18/18 passed in 600s" with `PASS ds2_journal_end 214s` and no retries (`build/vf2-all.txt`).
- check-scenarios: pass - The changed steps only point the `dialog` steps at the narration copies the engine really opens when relics are used on statues 3094-3096 (`S124BBDE`, `S124BBE0`, `S124BBE1`), and the trace check passes on the DT value written by the choice taken, not on a value the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows one loosened wait, `until Global("JQD2TMP1","GLOBAL",1)` raised from 5000 to 30000 ms; the task explains why with archived run timings (the block always fires but runs late on a loaded machine, as the sibling `JQD2END1` wait already allowed 30 s), and the "temple added its quest" expect after it is unchanged.
- check-todo-delta: n/a - No translator or patch code changed (no `tools/translate` diff), only a scenario and docs.
- check-followups: pass - The only new task, `harness-dt-trace-stale-value.md`, fixes a harness weakness where a repeated dialog name passes the trace check on an old DT value; that is separate from this task's "Done when".

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
