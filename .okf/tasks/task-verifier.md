---
type: task
title: 'A second, fresh session checks each done task before it merges'
description: 'The author marks its own task done; workers.py should run a separate verifier session (fresh context, other model if available) that must run things and returns pass or reasons.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/finish-suite-gate.md]
touches: [tools/workers.py, tools/session.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [workflow, testing, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# A second, fresh session checks each done task before it merges

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- The Gemini cross-audit (review-claude-work-gemini, 2026-12-03) read 22 tasks at once and found real weak tests, but passed `ds2_death_give` as fine without running it on a full build. A broad read-only review after the merge is too late and too shallow.
- User (2026-12-04): Neon is used because its tokens are available. Use it here: one task, a fixed checklist, before the merge.

## Approach
1. The worker stops after its commit (no `finish`). workers.py then starts a verifier session in the same worktree: fresh context, prompt = the task file, `git diff main...HEAD --stat` and the receipt. Harness choice by flag (`--verifier claude|gemini`), default the one that did not write the task.
2. Checklist the verifier answers with evidence (command + output tail), each pass/fail:
   - every "Done when" line is met, shown by a run it made itself, not by the author's notes;
   - each new scenario exercises the changed path (talk/click/press or the translated script firing), not a raw `do` of the engine action or a helper, and no expect only reads back a value the scenario set;
   - no expect, wait or timeout was loosened in an existing scenario without the task saying why and what now covers it;
   - translator tasks: the TODO-site delta ([todo-burndown-metric](/tasks/todo-burndown-metric.md)) is recorded and not negative without a reason;
   - follow-ups filed are new scope, not parts of this task's own "Done when".
3. Verdict `pass`: workers.py runs `finish`. `fail`: the reasons go into the task under "Verifier", state back to `open` with the worktree kept; after two fails `needs-user`.
4. The verifier may not edit code or scenarios (deny Edit/Write outside the task file).

## Done when
A smoke task whose scenario only reads back its own SetGlobal is sent back by the verifier, and a sound one merges, both through `workers.py --task`.

## Result (agent, 2026-12-04)
Built, not yet smoke-tested live. `tools/workers.py --verifier claude|off` (default `off`): with `claude`, the worker prompt tells a `done` session to commit, keep its worktree and end without `finish`; `verify()` then runs a fresh `claude -p` in the worktree (same pinned model; `Agent,Task,Edit,Write,NotebookEdit` disallowed) with the task file, `git diff main...HEAD --stat`, the receipts and the five-point checklist from Approach 2, and parses `check-*:` / `verdict:` / `reasons:`. Pass runs `session.py finish`; fail (or finish refusing, or the verifier leaving tracked files changed) appends `### Verifier fail N` under `## Verifier`, sets `task_state: open` (2nd fail: `needs-user` plus a question) and commits on the task branch, keeping worktree and claim. `session.py start` no longer resumes an orphan whose worktree task says `needs-user`; `status` marks it. `workers.py --selftest` covers parsing, prompt fill and two `record_fail`s (CRLF kept) in a throwaway repo: ok. Docs: AGENTS.md, task-workflow.md "Unattended workers".
Deviations: gemini as verifier is not wired (no headless Antigravity CLI in workers.py): filed [task-verifier-gemini](/tasks/task-verifier-gemini.md). Approach 4 is done by disallowing Edit/Write entirely; workers.py writes the verdict itself.

## Questions for the user
The "Done when" smoke needs two live `claude -p` runs launched by workers.py, which an unattended worker may not start (no nested sessions). Please run it from a plain PowerShell window in the main checkout:
1. Add a throwaway task `verifier-smoke-bad` (tag `claude-only`): "add a DS1 scenario that does `SetGlobal(\"VSMOKE\",\"GLOBAL\",1)` and expects VSMOKE = 1". Run `.venv/Scripts/python.exe tools/workers.py --task verifier-smoke-bad --verifier claude`. Expect summary.log `VERIFY-FAIL` and a `## Verifier` entry in its worktree task file; then `session.py drop verifier-smoke-bad --force`.
2. Pick a small sound open task and run `workers.py --task <slug> --verifier claude`. Expect `VERIFIED` and a merge.
3. If both behave: should `--verifier claude` become the default? (one line in `main()`, plus the docstring and task-workflow.md).

## Smoke progress (2026-12-04)
- **Sound task: passed.** The user ran `workers.py --verifier claude` (3 workers, 22:47). `upstream-ctest-multiconfig` ended `done`, a fresh verifier ran `ctest` itself (7/7 started, only the known VFSTest failures), checked the signature, `tests/` unchanged and each checklist item, and logged `VERIFIED ... merged` (0.5 min, 5 turns, $0.34; `work/worker-logs/w1-20261204-225610-verify.jsonl`).
- **Reject path: queued.** Step 1 above would not fail reliably (the worker would just do the task right). [verifier-smoke-bad](/tasks/verifier-smoke-bad.md) (P1, open) is rigged instead: round 1 writes a wrong value in its own file on purpose and claims done; the verifier must fail it, the resumed round must fix it and pass. No build. It tests a plainly unmet Done-when, not the subtler case of a vacuous scenario (one that only reads back its own SetGlobal); that case is still untested.
- Question 3 (make `--verifier claude` the default) waits for that result.

Answer (user, 2026-12-05): yes, `--verifier claude` is the default. Already in main since 7042cb6 (`workers.py` defaults `verifier = True`; `--verifier off` skips it).
