# dsport: agent instructions

This file is the one read every session needs (plus `CLAUDE.md` or `GEMINI.md` for your harness, and the questions in `.okf/project/resume.md`). Everything else is reference: open only the section a step needs. Full rules: `.okf/project/task-workflow.md` (session loop in detail, task fields, worktrees, rebuilder, workers) and `.okf/project/working-rules.md` (ownership, git, editing, testing, building). Traps earlier sessions hit: grep `.okf/project/pitfalls.md` before debugging a failure.

## Musts (user instructions)
- **You maintain dsport** (tools, port content, scenarios, OKF bundle): fix what you break, keep docs and tasks current. **GemRB is not ours**: never modify it or `D:\Downloads\gemrb\gemrb-wt\ship`; an engine change becomes a task (upstream PR or custom build, the user decides). Before reading GemRB source, read the GemRB page for that subsystem: the GemRB OKF bundle `D:\Downloads\gemrb\gemrb\.okf\` and `doc/en`, found through the [GemRB side map](.okf/engine/index.md#gemrb-side-map) or the concept's `GemRB side:` line (`tools/kb.py` searches them once [kb-lookup-tool](.okf/tasks/kb-lookup-tool.md) lands). Prefer what GemRB already does (IE formats, 2DA, ini flags, actions, GUIScript APIs) over a parallel mechanism.
- **Plan work as tasks**: a request becomes atomic task files in `.okf/tasks/` (honest `depends_on`, `touches`), worked one at a time. No subagents.
- **File follow-up tasks yourself, never ask**: any follow-up (bug, gap, cleanup, split-off part) becomes a task file in the current task's commit; list the new slugs in your summary. Only a real choice goes to the user, as a `needs-user` task with the question in it.
- **Edit `.py` and non-ASCII files only with Edit/Write**, never heredocs, `sed` or redirection (they corrupted files five times). Run tools with the venv's `python.exe`.
- **Never show a window or steal focus**: the harness runs GemRB on a hidden desktop.
- **Tests**: a harness scenario for each translated behaviour or fixed bug; read its report, never raw GemRB logs. All scenarios must pass (`tools/harness.py --all`) before a commit that touches the translator or the build.
- **Keep token use down**: Grep, then read the part you need (`tools/pydef.py FILE [NAME]` for Python); before reading GemRB source or debugging a failure, `tools/kb.py <words>` (both OKF bundles, GemRB docs/en, pitfalls.md; under 40 lines); compact tool output over large files, logs or diffs.
- One commit per task, its message naming the slug; never commit `build/`, `work/`, `extract/`, `ref/`. Never `git checkout` or switch branches.

## Session loop
1. **Start**, in the main checkout: `.venv/Scripts/python.exe tools/session.py start` (`--task <slug>` if the user named one, `--new <slug>` for new work: then write its task file). Never pick a task by hand. A non-zero exit usually means another session won the claim: run it again. It prints:
   - `WORKTREE <path>`: work only there (`CLAUDE.md` / `GEMINI.md` say how to enter it). `VENV <path>`: the Python to use.
   - `BUILD needed (touches ...)` / `BUILD not needed` / `BUILD unknown`: build the worktree's game (`tools/build_game.py`, stage per `SEEDED`) only if needed; when the work turns out to need it, add the path to `touches` and build.
   - `BASELINE ...`: main's last `harness.py --all`. It replaces a run of your own before your first change; its failing scenarios are not yours (unless that is the task). With `none` or `being made` and a build needed, run the suite yourself first.
   - `RESUME <slug>`: an orphaned worktree; continue from its `SESSION.md`.
2. **Work**: keep `SESSION.md` (worktree root, gitignored) current at every step boundary and before a build or full run, so a stopped session loses nothing. Prove the change with a scenario (the task's "Done when"). Write what you learned into the relevant concept (GemRB behaviour you read in C++: one entry in `.okf/engine/gemrb-facts.md` with the ship `file:line`; grep it before reading GemRB source), set `task_state: done` plus a one-line result in the task, regenerate the board (`tools/okf_tasks.py`), commit.
3. **Finish**: stop every background task you started in the worktree, leave it, then in the main checkout `.venv/Scripts/python.exe tools/session.py finish <slug>` (merge, cleanup, queues main's rebuild). On a conflict: `git merge main` in the worktree, resolve, retest, commit, finish again.
4. Start again for the next task, or stop: keep sessions to a few tasks; after a long pause start a fresh session.
- Unattended workers (`tools/workers.py`) get a prompt saying so: never wait for the user there; blockers become `needs-user`, then finish.

## Reporting & user commands
- **Commands for a separate window**: when the user needs to run something themselves (launching the game, a manual test), give pasteable PowerShell commands with `cd` to the right folder first, quoted absolute paths (`& "..."`), and no paths relative to a worktree. Say what they will see and when to close it.
- **GemRB working directory**: `gemrb.exe -c <cfg>` must be launched from `D:\Downloads\gemrb` (`cd D:\Downloads\gemrb` first); launching it from another directory aborts with `"Unable to create cache directory"`, even when the cache folder exists.
- **FYI vs. decision**: in reports and end-of-task summaries, only call something a decision when the user actually has to choose. Split "needs your input" (real open choices) from "worth knowing" / FYI (settled defaults, behaviour changes, caveats).
