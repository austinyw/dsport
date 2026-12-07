---
type: task
title: 'Workers: a finish refusal after a verifier pass is not a verifier fail'
description: 'When the verifier passes and session.py finish refuses, workers.py records a verifier fail and reopens the task (53 of 69 verifier-stage failures; 15 went to needs-user). Handle the refusal by its kind instead: rerun the gate, merge main, or hand back only what a worker must fix.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/suite-gate-targeted.md]
touches: [tools/workers.py, tools/session.py, .okf/project/task-workflow.md]
tags: [workflow]
reads: [.okf/tasks/suite-gate-slimdown-plan.md]
verify_none: 'workflow tools only; proven by workers.py selftest and one worker run'
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-07T02:50:00Z
---

# Workers: a finish refusal after a verifier pass is not a verifier fail

## Goal
A task the verifier passed is not sent back to a worker, or to the user, because of a stale receipt, a flake or a merge conflict in the board.

## Context
- `workers.verify` (around the "the verifier passed it, but session.py finish refused" line): any refusal goes to `record_fail`, which appends `### Verifier fail N`, sets the task `open`, and on the 2nd fail `needs-user`.
- Numbers: [suite-gate-slimdown-plan](/tasks/suite-gate-slimdown-plan.md). Refusal kinds seen in `summary.log`: stale or missing receipt, branch behind main, flaky or baseline-accepted DS2 failures listed as notes next to another refusal, a missing `--prove` / `covers_existing`, a merge conflict.
- Do this after [suite-gate-targeted](/tasks/suite-gate-targeted.md): it removes some kinds and makes a gate rerun cheap.

## Approach (a suggestion)
- `session.py finish` prints one machine-readable line per refusal, e.g. `REFUSED receipt-stale ds1`, `REFUSED gate-failed <scenario>`, `REFUSED conflict <file>`, `REFUSED prove-missing <scenario>`.
- `workers.py` acts on the kind, without a model session where it can:
  - `receipt-stale` / `receipt-missing`: run `harness.py --gate` in the worktree, then `finish` again (once).
  - `gate-failed`: rerun those scenarios once with `--retry 0`; still failing is a real fail, recorded as today.
  - `conflict`, `prove-missing` and anything unknown: back to a worker as `open` with the reason, in a `## Finish` section, not counted as a verifier fail and never escalated to `needs-user` by count.
- summary.log gets its own labels (`GATE-RETRY`, `FINISH-REFUSED`), so verifier fails can be counted apart.

## Done when
- A `workers.py` selftest fakes each refusal kind and checks the action taken and the label logged.
- `VERIFY-FAIL` / `VERIFY-NEEDS-USER` are only written for a verifier `verdict: fail`.
- task-workflow.md's "Verifier" bullet describes the new handling.

## Result (2026-12-07)
- `tools/session.py`: `suite_gate` (`_refused_lines`) and `finish` (merge conflicts) emit machine-readable `REFUSED <kind> <arg>` lines (`receipt-missing`, `receipt-stale`, `gate-failed`, `prove-missing`, `verify-missing`, `conflict`).
- `tools/workers.py`: added `parse_refused`, `record_finish_refusal` (writes under `## Finish`, sets `task_state: open`, never increments verifier fails or escalates to `needs-user`), and `handle_finish_refusal` (`receipt-stale`/`receipt-missing` runs `--gate` and retries `finish` once -> `GATE-RETRY`; `gate-failed` reruns failing scenario(s) once and refreshes `--gate` if they pass -> `GATE-RETRY`, else `FINISH-REFUSED`; `conflict`/`prove-missing`/`verify-missing`/unknown -> `FINISH-REFUSED`). `VERIFY-FAIL`/`VERIFY-NEEDS-USER` now fire only on a verifier `verdict: fail`.
- Updated `.okf/project/task-workflow.md` ("Verifier" bullet).
- Verified: `tools/workers.py --selftest` (`ok`, covering all 7 refusal paths + repeated refusals never escalating) and `session._refused_lines` unit check (`ok`).
