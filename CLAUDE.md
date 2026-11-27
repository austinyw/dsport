# dsport: instructions for Claude

Start every session at `.okf/index.md` (project status, working rules, task workflow, task board, ideas inbox).

## How to work (user instruction, 2026-11-24; revised: no subagents)
- Even when the user asks for a task directly, it should usually go into OKF first: plan it and break it into discrete, atomic task concepts in `.okf/tasks/` (honest `depends_on` and `touches`), then work them one at a time in this session.
- Each task follows `.okf/project/task-workflow.md` and `.okf/project/working-rules.md` (run scenarios, record lessons in concepts, set `task_state`, one commit per task).
- Keep token use down: prefer local tools with compact output over reading large files, logs or diffs.

## Resuming (user instruction, 2026-11-26)
- At session start, read `.okf/project/resume.md` first and continue from its "Next step".
- Keep it current: rewrite it at every task boundary and before each build or full scenario run, so a session can stop at any time (usage limits) without losing work.
- After a long pause, prefer a new session that resumes from that file over continuing a large old one (the prompt cache has expired; re-reading a big context uncached is expensive). Keep sessions short: a few tasks, then `/clear`.

## Parallel Worktree Rules
- Never run `git checkout` or switch branches. Commit only to the branch currently checked out in this worktree.
- Only modify task files belonging to your assigned stream.
- Each worktree builds and tests into its own `build/` (`tools/paths.py`) and keeps its own `.okf/project/resume.md`; how to start, merge and clean up a worktree: "Parallel sessions" in `.okf/project/task-workflow.md`.
