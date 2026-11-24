# dsport: instructions for Claude

Start every session at `.okf/index.md` (project status, working rules, task workflow, task board, ideas inbox).

## How to work (user instruction, 2026-11-24)
- Even when the user asks for a task directly, it should usually go into OKF first: break it into discrete task concepts in `.okf/tasks/` (honest `depends_on` and `touches`), then have **subagents** do almost all of the work.
- The main session is a manager: plan, create/split tasks, pick work with `tools/okf_tasks.py --plan N`, hand each subagent one task path, review their reports, merge, update the board. Avoid reading large files, logs or diffs in the main session; sessions balloon in token usage otherwise.
- Each subagent follows `.okf/project/task-workflow.md` and `.okf/project/working-rules.md` (run scenarios, record lessons in concepts, set `task_state`, one commit per task).
