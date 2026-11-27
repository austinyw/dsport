---
type: playbook
title: "Task workflow"
description: "How a session plans work into atomic tasks in /tasks/, picks one, works it and closes it."
status: draft
tags: [workflow, tasks, planning]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §7 checklist (removed; replaced by /tasks/)"
---

# Task workflow

All open work lives in [/tasks/](/tasks/index.md), one concept per task. The board is generated: never edit `tasks/index.md` by hand.

## Task fields
| Field | Meaning |
|---|---|
| `task_state` | `open`, `in-progress`, `done`, `needs-user` (a decision or check only the user can give), `later` (epic, to be split) |
| `priority` | 1 first … 3 |
| `size` | S (under an hour), M (a session), L (several sessions; split if you can) |
| `depends_on` | tasks that must be `done` first. A task with none open is **ready**. |
| `touches` | the repo files/directories it mainly edits. Two tasks may run in parallel only if their `touches` do not overlap. |

Body: Goal, Context (links to the concepts to read first), Approach (a suggested plan, not binding), Done when (the acceptance check, normally a harness scenario), Depends on.

## Commands (from dsport/)
- `.venv/Scripts/python.exe tools/okf_tasks.py` rewrites the board and prints counts.
- `… tools/okf_tasks.py --ready` lists ready tasks by priority.
- `… tools/okf_tasks.py --plan N` picks up to N ready tasks with disjoint `touches` (tasks that do not conflict, e.g. to batch into one session).
- `… tools/okf_tasks.py --check` fails on unknown dependencies or cycles.

## Taking a task
1. Read [Working rules](/project/working-rules.md) and the concepts the task links under Context. Run `tools/harness.py` on the existing scenarios first: they must pass before you change anything ([Scenario format](/testing/scenario-format.md)).
2. Set `task_state: in-progress` and regenerate the board.
3. Work. Edit only what the task needs; if you must touch a file outside `touches`, add it to the list.
4. Prove it: add or extend a scenario that shows the behaviour (the "Done when" line).
5. Write what you learned into the relevant concept (not into the task), set `task_state: done`, add a one-line result under the task's Goal, regenerate the board, commit (one commit per task, message names the task slug).
6. New work you discover becomes a new task file with honest `depends_on` and `touches`; a decision only the user can make becomes `needs-user`, with the question in the body.

## Planning
- Work is done in the main session, one task at a time; subagents are not used (user instruction, 2026-11-24).
- Before starting a request, plan it: split it into atomic tasks (one goal, one acceptance check, one commit each) with honest `depends_on` and `touches`, then take them in dependency order.
- `touches` still matters: it shows which tasks can be batched and which files several tasks regenerate (e.g. `gemrb/override/action.ids`).
- Long dependency chains: items ([Convert DS items to ITM](/tasks/item-itm-conversion.md) → [GIVE/TAKE/SEARCH/DROP](/tasks/item-script-actions.md) → [USEWITH replies](/tasks/usewith-dialogue-replies.md)) and the installer ([plaintext areas](/tasks/plaintext-areas.md) → [stage split](/tasks/installer-stage-split.md) → [round trip](/tasks/round-trip-test.md)).

## Parallel sessions (worktrees)
Two sessions may work at once, each in its own git worktree (`claude --worktree <name>` or EnterWorktree, under `dsport/.claude/worktrees/<name>`, on its own branch), on tasks that `okf_tasks.py --plan 2` picks (disjoint `touches`).
- Every build, test run and log goes to that checkout's `build/` (paths: `tools/paths.py`; GUIScripts deploy to `build/gui`, not the GemRB folder). `extract/`, `ref/` and `.venv/` are read from the main checkout when the worktree has none, so nothing needs copying; run tools as `<main>/.venv/Scripts/python.exe tools/...` from the worktree.
- A worktree build is a full one (~70 s, ~3 GB): build there before running scenarios.
- `resume.md` is per checkout: each session keeps its own. `tasks/index.md` is generated: after a merge, regenerate it (`okf_tasks.py`) instead of resolving its conflicts.
- When the task is done: commit on the worktree branch, merge it into main from the main checkout, then `tools/clean_build.py` in the worktree and `git worktree remove`.
- Timing flakes (hostile_turn, set_door) may show up more often while two games run: rerun before investigating.

## Ideas
The user drops ideas into [the ideas inbox](/ideas/inbox.md). At the start of a session, turn each into an idea concept in `/ideas/` (`idea_state: open`); when accepted, link or create the tasks and set `idea_state: accepted`; when rejected, set `rejected` with the reason. Remove handled bullets from the inbox.
