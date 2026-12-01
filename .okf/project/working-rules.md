---
type: playbook
title: "Working rules"
description: "How sessions work on dsport: commits, testing, editing, focus, token use."
status: draft
tags: [workflow, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §4 tooling lessons and §7 (removed; content moved here)"
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: "FEATURES.md (removed)"
---

# Working rules

Applies to every session (subagents are not used). How to pick work: [Task workflow](/project/task-workflow.md).

## Native engine features first (user instruction, 2026-11-26)
Wherever possible, use what GemRB already does: IE formats and fields, 2DA tables, `unhardcoded/` and gem-*.ini flags, script actions/triggers, GUIScript APIs. Don't build a parallel mechanism in scripts or Python. Before a new mechanism, check [GemRB reference](/reference/gemrb-reference.md): the local `doc/en` (Engine/, Tables/), then the shipped source `D:\Downloads\gemrb\gemrb-wt\ship` and the web docs. When the engine can't do it, write down why in the task's Result.

## Never modify GemRB (user instruction, 2026-11-26)
The port must run on other people's stock GemRB installs. Never edit GemRB's binaries, core code, or its shipped files outside our game folder; all fixes go into dsport's tools and the files they generate (override, GUIScripts/darksun, cfg). When GemRB rejects our data (e.g. an assertion), fix the data we write. For inspecting upstream GemRB master or staging commits on branches for upstream MRs (once the user decides on an engine change), use the GemRB clone `D:\Downloads\gemrb\gemrb` with one worktree per MR, `D:\Downloads\gemrb\gemrb-wt\pr-<slug>` from `upstream/master`; keep `D:\Downloads\gemrb\gemrb-wt\ship` (which matches our shipped 0.9.5 binary) read-only.

## Git
- dsport is a local git repo (no remote). **Commit after each working step**; files once vanished in a checkpoint rewind (2026-11-23 13:08), which is why the repo exists.
- Never commit `build/`, `work/`, `extract/` or `ref/` (SSI data or clones).

## Editing
- **Never** write or edit Python or non-ASCII files through shell heredocs, `sed`, `-c`, or shell redirection: both Bash heredocs and Windows shells mangle `\n`/`\0` escapes and non-ASCII characters (e.g. §) — it corrupted files five times. Use your file-editing tools (`Edit`/`Write`) only.
- Run Python tools that need numpy/PIL or GemRB with `.venv/Scripts/python.exe` (under WSL, redirect `< /dev/null` so Windows `.exe` interop does not stall on the PTY stdin); system Python lacks numpy/PIL.
- Keep shell commands portable across Windows PowerShell and WSL bash where possible, and prefer Python stdlib or `git` over Unix-only text utilities when documenting shared commands.

## Testing
- Write a harness scenario for each translated behaviour or bug and read its report, never raw GemRB logs ([Play-test harness](/testing/play-test-harness.md), [Scenario format](/testing/scenario-format.md)). Logs are expensive to read.
- **Never show a window or steal focus**: the user watches videos while tests run. The harness runs GemRB on a hidden desktop; `--foreground` only when the user asks.
- A test that passes may pass by accident (`move_trigger` once did): check that the setup really puts the party where the scenario says.
- Don't run smoke tests before archiving the user's GemRB.log (run_capture and the harness archive it to build/playlogs/ first).
- All scenarios must pass before a commit that touches the translator or build: `tools/harness.py --all` (4 at a time, ~3 min; see [Scenario format](/testing/scenario-format.md)).

## Knowledge
- This bundle replaces PLAN.md, NOTES.md, FEATURES.md and the docs/ notes (removed 2026-11-24). Record durable findings in the relevant concept, open work as a task in [/tasks/](/tasks/index.md), and the user's ideas in [/ideas/](/ideas/index.md).
- Token economy (user idea, accepted): prefer local tools and scripts that print compact summaries over reading large files or logs into context; review periodically which tasks are token-heavy ([task](/tasks/token-usage-review.md)).
