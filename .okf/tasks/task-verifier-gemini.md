---
type: task
title: 'workers.py verifier on Gemini (Antigravity)'
description: 'task-verifier wired only `--verifier claude`; the task asked for the harness that did not write the task (Gemini for Claude workers) as the default verifier.'
status: draft
task_state: rejected
priority: 3
size: S
depends_on: [/tasks/task-verifier.md]
touches: [tools/workers.py, .okf/project/task-workflow.md]
tags: [workflow, testing, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# workers.py verifier on Gemini (Antigravity)

**Opened (agent, 2026-12-04):** follow-up of [task-verifier](/tasks/task-verifier.md).

## Context
- task-verifier asked for `--verifier claude|gemini`, default the harness that did not write the task. workers.py only launches `claude -p`; there is no headless Gemini/Antigravity invocation in the repo, so only `claude` was wired (`verify()` calls `launch()`).

## Approach
1. Find the headless command for Antigravity/Gemini (prompt on stdin, final text parseable, a turn or cost cap, cwd = the task worktree, no file edits) and how its hooks/guard apply.
2. Add a `launch_gemini()` beside `launch()` and `--verifier gemini`; reuse `VERIFY_PROMPT`, `fields_of` and `record_fail` unchanged.

## Done when
`workers.py --task <slug> --verifier gemini` sends back a smoke task whose scenario only reads back its own SetGlobal (summary.log `VERIFY-FAIL`).

## Outcome (claude worker, 2026-12-05)
- `tools/workers.py --verifier gemini` is wired: `launch_gemini()` runs Antigravity's `agy -p` in WSL on the task worktree (prompt on stdin as stream-json), `final_result` maps agy's result event, `verify_prompt(kind='gemini')` gives the WSL VENV path, the time limit and a WSL note; `VERIFY_PROMPT`, `fields_of` and `record_fail` are unchanged. `--selftest` covers the gemini prompt and agy result parsing. Details and the reasons for WSL: task-workflow.md, "Gemini as verifier".
- What I found about the headless command: the Windows `agy` (1.5.25, Windows 10) has no Auto mode, so a headless run denies every command; its allow rules (`command(...)`) only match an exact command line, so an allow-list cannot cover a verifier's runs. WSL's `agy` (1.5.23) runs commands in its sandbox without asking, Windows `python.exe` / `git.exe` through interop included. A `--settings` file denying `write_file`/`edit_file`/the other edit and subagent tools blocks edits (checked live: `write_file` refused).
- Checked, not the full Done-when: on a throwaway rigged branch (task "done", its scenario `do`es `SetGlobal("DS_SHOP_OPEN",...,1)` then expects it) the Gemini verifier gave `verdict: fail` (check-done-when and check-scenarios fail: "raw `do` ... reads back the global value the scenario itself just set"), changed no tracked file, and `record_fail` committed `### Verifier fail 1`. 1 turn, about 23k tokens, under a minute.

## Questions for the user
1. **Run the end-to-end smoke** (the literal Done-when): I did not run it. It needs a smoke task on main (a worker's new task lands only on its branch, and `proposed` until you promote it) and a nested `workers.py` launching another `claude -p` plus a Gemini session from inside a worker, which is yours to start. Promote [verifier-gemini-smoke](/tasks/verifier-gemini-smoke.md) and run, in a plain PowerShell window in the main checkout: `.venv/Scripts/python.exe tools/workers.py --task verifier-gemini-smoke --verifier gemini`. Expected in summary.log: `DONE`, then `VERIFY-FAIL verifier-gemini-smoke`.
2. **Default verifier**: the parent task asked for "the harness that did not write the task" (Gemini for Claude workers) as the default. I kept the default `claude` until the smoke run passes and you choose. Gemini spends your Gemini quota and reports no dollar cost; it has no turn cap (stopped after 120 min). Make `gemini` the default?
3. FYI, not a decision: my one attempt to run the Windows agy with `--dangerously-skip-permissions` (to test a deny rule) was refused by Claude Code's auto-mode classifier, so that route is untested. If you'd rather run the Windows agy that way, say so; WSL works without it.

## Closed (user, 2026-12-06)
Rejected: the default verifier stays `claude`; the user does not expect to use Gemini much. The end-to-end smoke ([verifier-gemini-smoke](/tasks/verifier-gemini-smoke.md)) is closed too. The merged `--verifier gemini` code stays as it is, unused.
