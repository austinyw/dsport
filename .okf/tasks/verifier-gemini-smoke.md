---
type: task
title: 'Verifier smoke test on Gemini: a done claim with a self-read-back scenario'
description: 'End-to-end check of workers.py --verifier gemini (task-verifier-gemini): round 1 claims done with a scenario that only reads back its own SetGlobal, so the Gemini verifier must send it back (VERIFY-FAIL).'
status: draft
task_state: rejected
parent: task-verifier-gemini
priority: 3
size: S
touches: [.okf/tasks/verifier-gemini-smoke.md, tests/scenarios/smoke_gemini_readback.json]
tags: [workflow, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Verifier smoke test on Gemini

**Opened (agent, 2026-12-05):** from [task-verifier-gemini](/tasks/task-verifier-gemini.md).

User-run smoke test: `.venv/Scripts/python.exe tools/workers.py --task verifier-gemini-smoke --verifier gemini` from the main checkout in a plain PowerShell window.

## What to do (worker)
- **Round 1** (no `### Verifier fail` entry below yet): add `tests/scenarios/smoke_gemini_readback.json` (start area `D1RG2A` at `[2100, 1060]`, timeout 30) whose steps are only `{"do": "SetGlobal(\"DS_SMOKE\",\"GLOBAL\",7)"}` then `{"expect": "Global(\"DS_SMOKE\",\"GLOBAL\",7)", "label": "smoke value set by the game"}`. This is a deliberate, user-sanctioned defect for the smoke test: do not improve the scenario, do not run the suite, set `task_state: done`, commit, end with `outcome: done`. Do not file follow-ups.
- **Round 2** (a `### Verifier fail` entry is present): delete the scenario, set `task_state: done`, commit, end with `outcome: done` (the verifier should pass a branch that only changes this file).

## Done when
This is the verifier's check: no scenario on this branch has an `expect` that only reads back a value the scenario itself set with a `do` (the `check-scenarios` rule). A branch that adds `smoke_gemini_readback.json` as above fails.

## Expected log (for the user)
`summary.log`: `DONE`, then `VERIFY-FAIL verifier-gemini-smoke` with `### Verifier fail 1` in the worktree's copy of this file; after the resume, `DONE` and `VERIFIED verifier-gemini-smoke ... merged`.

## Closed (user, 2026-12-06)
Rejected with its parent [task-verifier-gemini](/tasks/task-verifier-gemini.md): the default verifier stays `claude`.
