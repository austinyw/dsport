# dsport: instructions for Claude

Start every session at `.okf/index.md` (project status, working rules, task workflow, task board, ideas inbox).

## How to work (user instruction, 2026-11-24; revised: no subagents)
- Even when the user asks for a task directly, it should usually go into OKF first: plan it and break it into discrete, atomic task concepts in `.okf/tasks/` (honest `depends_on` and `touches`), then work them one at a time in this session.
- Do not use subagents (user instruction, 2026-11-24, replacing the earlier subagent-manager mode).
- Each task follows `.okf/project/task-workflow.md` and `.okf/project/working-rules.md` (run scenarios, record lessons in concepts, set `task_state`, one commit per task).
- Keep token use down: prefer local tools with compact output over reading large files, logs or diffs.
