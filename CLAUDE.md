# dsport: instructions for Claude

Start every session at `.okf/index.md` (project status, working rules, task workflow, task board, ideas inbox).

## Ownership (user instruction, 2026-11-28)
Claude is responsible for maintaining the dsport code base: tools, port content, scenarios and the OKF bundle. Keep it healthy without being asked: fix what you break, clean up or refactor what has grown hard to work with, keep docs and tasks current, and file tasks for problems you notice. GemRB is not ours. Never modify the shipped engine or `ref/gemrb-src`. An engine change becomes a task: an upstream PR or a custom build, decided by the user.

## How to work (user instruction, 2026-11-24; revised: no subagents)
- Even when the user asks for a task directly, it should usually go into OKF first: plan it and break it into discrete, atomic task concepts in `.okf/tasks/` (honest `depends_on` and `touches`), then work them one at a time in this session.
- Each task follows `.okf/project/task-workflow.md` and `.okf/project/working-rules.md` (run scenarios, record lessons in concepts, set `task_state`, one commit per task).
- Keep token use down: prefer local tools with compact output over reading large files, logs or diffs.

## Session loop: every task in its own worktree (user instruction, 2026-11-26)
Several sessions may run at once. The user never manages git or worktrees; each session does it itself:
1. **Start** (in the main checkout `dsport/`): `.venv/Scripts/python.exe tools/session.py start`. It either resumes an orphaned worktree (a stopped session's, idle > 2 h) or claims the first ready task that no other session holds and whose `touches` overlap none held. If the user named a task: `start --task <slug>`; for new work the user asks for: `start --new <slug>` and write the task file(s) in the worktree. Then **EnterWorktree with `path`** = the printed `WORKTREE` path. Never pick a task by hand: the claim is what keeps two sessions apart.
2. **Work** in the worktree (task-workflow + working rules). Run tools with the main checkout's venv: `../../../.venv/Scripts/python.exe tools/...`. Build there first (its own `build/`). Only modify files your claimed task needs.
3. **Finish**: commit on the worktree's branch (`task/<slug>`), then **ExitWorktree `keep`**, then in the main checkout `.venv/Scripts/python.exe tools/session.py finish <slug>` (merges into main, removes worktree and branch, releases the claim). On a conflict it aborts: EnterWorktree the path again, `git merge main`, resolve, retest, commit, finish again.
4. Then `start` again for the next task, or stop (keep sessions short: a few tasks, then `/clear`).
- Never run `git checkout` or switch branches; commit only to the branch of the worktree you are in. `session.py status` shows who holds what; `session.py drop <slug>` gives a claim up (ask the user before `--force`, which discards commits).

## Resuming (user instruction, 2026-11-26)
- Each worktree has its own resume file, `SESSION.md` at the worktree root (gitignored, removed with the worktree). Keep it current: rewrite it at every step boundary and before each build or full scenario run, so a session can stop at any time (usage limits) without losing work. A session that resumes an orphan reads it first and continues from its "Next step".
- `.okf/project/resume.md` (committed) holds shared notes: open questions for the user and pitfalls. Read it at start; add to it only in a task commit, never rewrite it whole.
- After a long pause, prefer a new session (it adopts the orphaned worktree) over continuing a large old one (the prompt cache has expired; re-reading a big context uncached is expensive).
