---
type: task
title: 'Guard hook: point at the matching doc when an agent reads GemRB source or a run fails'
description: 'Extend claude_guard.py to add a short note with the relevant bundle page on the first read into GemRB core, and the matching pitfalls on a failing harness or build run.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/kb-lookup-tool.md]
touches: [tools/hooks/claude_guard.py, .claude/settings.json, CLAUDE.md, GEMINI.md]
tags: [workflow, docs, hooks, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T07:20:00Z
---

# Guard hook: point at the matching doc when an agent reads GemRB source or a run fails

**Opened (user request, 2026-12-04):** from [docs-lookup-tasks](/tasks/docs-lookup-tasks.md).

## Context
Measured over the 223 worker runs that finished a task (2026-12-01..04, tool calls matched by path): GemRB bundle `D:/Downloads/gemrb/gemrb/.okf` opened in 0 runs; `pitfalls.md` in effectively 0 although the worker prompt names it; GemRB `doc/en` or `gemrb-reference.md` in 11 (4%); GemRB C++ source in 112 (50%, 1,381 calls); dsport's own concepts in 200 (89%), because task files link to them. Agents read what is put in front of them and do not go looking. `tools/hooks/claude_guard.py` already runs on every Bash/PowerShell call.

## Approach
1. PreToolUse on Read/Grep/Glob and shell calls whose target is under GemRB source (`gemrb-wt/*/gemrb/core`, `plugins`, `GUIScripts` of the engine): the first time per session and per subsystem folder (GameScript, Scriptable, GUI, plugins/<name>, ...), allow the call and add context: "GemRB bundle page for this area: <path> (describes upstream master; our binary is 0.9.5)" plus the dsport concept that covers it when one exists. Map folders to pages in a small table in the guard; unknown folder = the bundle index.
2. PostToolUse on shell calls that ran `harness.py`, `build_game.py` or `build_ds2.py` and whose output shows a failure: run the kb matcher over the failing scenario name and the first error lines, and add up to three matching `pitfalls.md` entries (`path:line` + first sentence). Nothing when no entry matches.
3. Non-blocking always: never deny a call for this. Once per session per key (state in the session's temp folder), so the same note is not repeated.
4. Gemini/Antigravity has no such hook: write the equivalent rule into GEMINI.md, or note that it is not enforced there.
5. Extend `claude_guard.py --selftest` with cases for both nudges, and check with `claude -p` that the added context reaches the model (hook output format per the Claude Code hooks reference: look it up, do not guess the JSON shape).

## Done when
- The selftest covers: first core read gets the note, second read of the same folder does not, a failing `harness.py` output with a known pitfall gets that entry, a passing run gets nothing.
- One real worker run's log shows a nudge followed by the agent opening the named page.

## Result
Done 2026-12-04: `claude_guard.py` adds the GemRB bundle page (plus `gemrb-facts.md` and a dsport concept where mapped) on the first Read/Grep/Glob/shell touch of each GemRB source folder, and up to three `pitfalls.md` entries on a failing harness/build run (PostToolUse and PostToolUseFailure, registered in `.claude/settings.json`); each note once per session, never a block. Selftest covers all four "Done when" cases; piped hook JSON gives the documented `hookSpecificOutput.additionalContext` shape. A live `claude -p` check was denied to the unattended worker (pitfalls.md), so the real-worker-log check moved to [docs-hook-nudges-verify](/tasks/docs-hook-nudges-verify.md). GEMINI.md carries the same rule by hand (not enforced there).
