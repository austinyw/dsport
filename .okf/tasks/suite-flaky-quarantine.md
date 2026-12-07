---
type: task
title: 'Quarantine repeat flakers: out of the gate and the baseline, one fix task each'
description: 'A scenario that keeps flaking in work/flaky.log stops counting in the finish gate and in main''s baseline regression check, and gets one task to fix it. Ends the --force overrides and the per-occurrence baseline-regression tasks for the D2RG44 scenarios.'
status: draft
task_state: done
verify_none: 'tooling/workflow change proven by receipt.py --selftest (32/32 OK), mainbuild.py --selftest (ok), receipt.py --flaky, and both DS1 (156/156) and DS2 (25/27, 2 quarantined failed, exit 0) suite receipts'
result: 'Added tests/quarantine.json (4 D2RG44 scenarios -> ds2-d2rg44-load-hang), quarantine support in receipt.py/mainbuild.py/harness.py, receipt.py --flaky, and workflow docs; selftests 32/32 + ok, DS1 156/156, DS2 25/27 + 2 quarantined failed (exit 0)'
priority: 1
size: M
depends_on: []
touches: [tools/receipt.py, tools/mainbuild.py, tools/harness.py, tests/quarantine.json, .okf/project/task-workflow.md, .okf/testing/scenario-format.md]
tags: [workflow, harness, testing]
reads: [.okf/tasks/suite-gate-slimdown-plan.md]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-07T02:50:00Z
---

# Quarantine repeat flakers

## Goal
A scenario known to flake under load no longer blocks a merge, no longer needs a user `--force`, and no longer files a `baseline-regression-<date>-<n>` task each time it times out.

## Context
- Numbers: [suite-gate-slimdown-plan](/tasks/suite-gate-slimdown-plan.md). `work/flaky.log` (main checkout) has `date slug game scenario` lines, written by `receipt.log_flaky`.
- All 7 `work/force.log` entries and `baseline-regression-2026-12-06-1` to `-4` are the D2RG44 load timeouts ([ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)): `ds2_death_give`, `ds2_journal_end`, `ds2_allegiance`, `ds2_death_clone_loot`.
- Gate: `receipt.check`. Regression tasks: `mainbuild.lost_scenarios` / `report_regression`.

## Approach (a suggestion)
- A committed list, `tests/quarantine.json`: `{"<scenario>": {"since": "<date>", "task": "<slug>", "why": "..."}}`. Committed, so the user sees and controls it; not derived at run time.
- `harness.py --all` still runs quarantined scenarios and reports them in their own line (`quarantined: 3 passed, 1 failed`), with no rerun (the rerun of a load timeout only waits it out again).
- `receipt.check`: a quarantined scenario's failure or flake is a note, never a refusal. A task whose `verify:` names a quarantined scenario still needs it to pass.
- `mainbuild`: a quarantined scenario is never "lost", so no regression task.
- `tools/receipt.py --flaky [--days N]`: a table of flakes per scenario from `work/flaky.log`, marking those at or over a threshold (suggest 5 in 7 days) that are not yet quarantined. Adding one to the list stays a commit by a session or the user, with the fix task named in it.
- Seed the list with the four D2RG44 scenarios, task `ds2-d2rg44-load-hang`. Removing a scenario from the list is part of its fix task's "Done when".

## Done when
- `receipt.py --selftest` covers: quarantined failure does not refuse; quarantined `verify:` failure does refuse.
- `mainbuild.py`'s regression selftest covers: a quarantined scenario lost between two baselines files no task.
- The four D2RG44 scenarios are in `tests/quarantine.json`; `task-workflow.md` says how a scenario gets in and out.

## Result (2026-12-07)
- Added `tests/quarantine.json` seeded with `ds2_allegiance`, `ds2_death_clone_loot`, `ds2_death_give`, `ds2_journal_end` (`task: ds2-d2rg44-load-hang`).
- Updated `tools/receipt.py` (`load_quarantine`, `_quarantine_for`, `check` notes quarantined failures/flakes without refusing while `verify:` still refuses, `--flaky [--days N]`, 4 new selftest cases), `tools/mainbuild.py` (`lost_scenarios` skips quarantined scenarios + selftest), `tools/harness.py` (no rerun for quarantined scenarios, `quarantined: <P> passed, <F> failed` summary line, exit 0 on quarantined-only failures), and documented entry/exit rules in `.okf/project/task-workflow.md` and `.okf/testing/scenario-format.md`.
- Verified: `receipt.py --selftest` (32/32 OK), `mainbuild.py --selftest` (ok), `receipt.py --flaky`, DS2 suite `25/27` in 445 s (`quarantined: 2 passed, 2 failed`, exit 0), DS1 suite `156/156` in 836 s + 151 s reruns.
