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
