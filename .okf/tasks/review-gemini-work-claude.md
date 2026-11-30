---
type: task
title: 'Code and test audit of Gemini/Antigravity work (Claude/Opus only)'
description: 'Claude Code/Opus only — do not take in Gemini/Antigravity. Audit code, commits, and harness scenarios written by Gemini/Antigravity for bugs, sloppy or lazy implementations, and weak or misleading tests.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [.okf/tasks/review-gemini-work-claude.md]
tags: [review, audit, quality, claude-only]
generated:
  by: antigravity/gemini
  at: 2026-11-30T00:59:00Z
---

# Code and test audit of Gemini/Antigravity work (Claude/Opus only)

> **Agent/harness restriction:** Only **Claude Code / Opus** should take on this task. Do **not** claim or work this task in Gemini / Antigravity.

## Goal
Independently review work produced by the Antigravity / Gemini sessions across `tools/`, `gemrb/`, `tests/scenarios/`, and `.okf/` to catch bugs, sloppy or lazy code, non-native workarounds, and weak or misleading tests.

## Context
Two different agent/model setups (Claude Code / Opus and Antigravity / Gemini) are developing `dsport` in parallel. This task is the Claude/Opus-side peer review; the counterpart is [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).

## Approach
1. Identify commits and tasks authored by Gemini/Antigravity via `git log` and `.okf/tasks/*.md` (`generated.by`, commit history, recent merged branches). Focus especially on recent changes in `tools/translate/`, `tools/`, `gemrb/GUIScripts/darksun/`, and `tests/scenarios/`.
2. Audit for:
   - **Bugs & edge cases**: silent failures, wrong coordinates/units, race conditions, broken multi-instance/copy handling, regressions hidden behind broad guards or TODOs.
   - **Sloppy or lazy code**: unnecessary hacks where GemRB has a native feature ([Working rules](/project/working-rules.md)), copy-pasted logic, brittle magic numbers, dead code, or silent error swallowing.
   - **Bad or weak tests**: scenarios that pass by accident (e.g. weak `expect`s, missing negative checks, overly loose assertions, setup that doesn't actually exercise the changed code path, or flaky timing hidden by huge sleeps).
3. File discrete, atomic follow-up tasks in `.okf/tasks/` (with honest `priority`, `depends_on`, and `touches`) for every concrete issue found, referencing exact file paths, line ranges, and commit hashes. Do not bundle unrelated code fixes into this audit commit.

## Done when
- A thorough pass over Gemini/Antigravity's recent work is complete.
- Every concrete bug, code-quality issue, or weak test found is filed as an actionable task in `.okf/tasks/` (and the board regenerated), with a concise audit summary recorded under Result here.

## Depends on
- None
