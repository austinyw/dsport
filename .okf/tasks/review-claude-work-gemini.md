---
type: task
title: 'Code and test audit of Claude/Opus work (Gemini/Antigravity only)'
description: 'Gemini/Antigravity only — do not take in Claude Code/Opus. Audit code, commits, and harness scenarios written by Claude/Opus for bugs, sloppy or lazy implementations, and weak or misleading tests.'
status: draft
task_state: needs-user
priority: 4
size: M
depends_on: []
touches: [.okf/tasks/review-claude-work-gemini.md]
tags: [review, audit, quality, gemini-only]
generated:
  by: antigravity/gemini
  at: 2026-11-30T00:59:00Z
---

# Code and test audit of Claude/Opus work (Gemini/Antigravity only)

> **Agent/harness restriction:** Only **Gemini / Antigravity** should take on this task. Do **not** claim or work this task in Claude Code / Opus.

## Needs the user (2026-12-01)
Parked as `needs-user` by the user's request: `session.py start` cannot tell harnesses apart yet and kept handing this task to Claude Code sessions (twice on 2026-12-01). Question: when should this run? The user sets it back to `open` (or starts it in Antigravity with `session.py start --task review-claude-work-gemini`) once [session-start-agent-filter](/tasks/session-start-agent-filter.md) is done or a Gemini session is ready to take it.

## Goal
Independently review work produced by the Claude Code / Opus sessions across `tools/`, `gemrb/`, `tests/scenarios/`, and `.okf/` to catch bugs, sloppy or lazy code, non-native workarounds, and weak or misleading tests.

## Context
Two different agent/model setups (Claude Code / Opus and Antigravity / Gemini) are developing `dsport` in parallel. This task is the Gemini-side peer review; the counterpart is [review-gemini-work-claude](/tasks/review-gemini-work-claude.md).

## Approach
1. Identify commits and tasks authored by Claude/Opus via `git log` and `.okf/tasks/*.md` (`generated.by`, commit history, recent merged branches). Focus especially on recent high-impact changes in `tools/translate/`, `tools/`, `gemrb/GUIScripts/darksun/`, and `tests/scenarios/`.
2. Audit for:
   - **Bugs & edge cases**: silent failures, wrong coordinates/units, race conditions, broken multi-instance/copy handling, regressions hidden behind broad guards or TODOs.
   - **Sloppy or lazy code**: unnecessary hacks where GemRB has a native feature ([Working rules](/project/working-rules.md)), copy-pasted logic, brittle magic numbers, dead code, or silent error swallowing.
   - **Bad or weak tests**: scenarios that pass by accident (e.g. weak `expect`s, missing negative checks, overly loose assertions, setup that doesn't actually exercise the changed code path, or flaky timing hidden by huge sleeps).
3. File discrete, atomic follow-up tasks in `.okf/tasks/` (with honest `priority`, `depends_on`, and `touches`) for every concrete issue found, referencing exact file paths, line ranges, and commit hashes. Do not bundle unrelated code fixes into this audit commit.

## Done when
- A thorough pass over Claude/Opus's recent work is complete.
- Every concrete bug, code-quality issue, or weak test found is filed as an actionable task in `.okf/tasks/` (and the board regenerated), with a concise audit summary recorded under Result here.

## Depends on
- None
