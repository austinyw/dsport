---
type: task
title: 'A second, fresh session checks each done task before it merges'
description: 'The author marks its own task done; workers.py should run a separate verifier session (fresh context, other model if available) that must run things and returns pass or reasons.'
status: draft
task_state: open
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
