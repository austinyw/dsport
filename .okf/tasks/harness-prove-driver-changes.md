---
type: task
title: 'harness --prove: prove a scenario that tests a change to the test driver'
description: '--prove syncs the branch''s DSHarness.py and harness.py into the run on main''s game, so a scenario testing a driver fix passes on both sides and must claim covers_existing.'
status: draft
task_state: done
verify: [dialog_trace_stale]
priority: 4
size: S
parent: harness-dt-trace-stale-value
depends_on: []
touches: [tools/harness.py, tools/receipt.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T05:20:00-05:00
---

# harness --prove for test-driver changes

**Opened (agent, 2026-12-06):** from [harness-dt-trace-stale-value](/tasks/harness-dt-trace-stale-value.md).

## Context
- `dialog_trace_stale` tests a fix in `DSHarness.Choose`. `harness.py --prove` runs main's game with this checkout's `DSHarness.py` and `harness.py` (scenario-format.md, "Proving a new scenario"), so the base run passes too, and the scenario had to say `covers_existing` with a note on the by-hand proof (reverting the reset line made it FAIL).

## Approach
Let `--prove` take main's `DSHarness.py` (and main's `harness.py` report code, or a `git show main:` copy) for the base run when the branch changes them, or add a `"proves_driver"` key that runs the base with the branch's driver change reverted. Then drop `covers_existing` from `dialog_trace_stale`.

## Done when
`--prove dialog_trace_stale` records base FAIL / head PASS without a hand-made revert.

## Outcome (agent, 2026-12-10)
- New scenario key `"proves_driver"` (`harness.prove_driver`): `--prove`'s run on main's game gets the test driver without the tested change, through `DS_PROVE_DRIVER` (read by `sync_guiscripts`). `true` takes main's `DSHarness*.py` (change still on the branch); `"<commit>"` reverses that commit's own `DSHarness*.py` diff on this checkout's driver with `git apply` (change already merged; stops with a message if later edits overlap it). Documented in scenario-format.md, "Running".
- `dialog_trace_stale` drops `covers_existing` for `"proves_driver": "5b2043bf"`. `harness.py --prove dialog_trace_stale`: main's game FAIL (the choice is reported traced, as the 2026-12-06 hand proof), this build PASS; `prove dialog_trace_stale: OK`. The reversed driver differs from the checkout's by exactly the 6 reset lines (`git diff --no-index --stat`: 6 deletions).
- Checked by hand: `proves_driver: true` copies main's driver; a commit that does not touch `DSHarness*.py` (`HEAD~3`) stops with "changes no ...DSHarness*.py".
- Not done: `harness.py` changes are not taken out of the base run (the base run executes this checkout's `harness.py`); no scenario needs that yet.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: g harness-prove-driver-changes harness-prove-driver-changes: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\harness-prove-driver-changes\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate harness-prove-driver-changes --ds2` in the worktree (after its build), commit, then finish again task harness-prove-driver-changes has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

Resolved (2026-12-10): the branch changes tools/harness.py, so finish wants a DS2 receipt too; the worker-gate-every-game retry built DS2 here and its gate passed 12/12 (`build/receipt-ds2.json`). Added `verify: [dialog_trace_stale]` (PASS in receipt-ds1; prove.json base FAIL / head PASS). The verifier had passed the work; state back to done.
