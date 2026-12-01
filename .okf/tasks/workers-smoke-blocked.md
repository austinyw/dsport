---
type: task
title: 'Unattended workers for Antigravity?'
description: 'Find out whether the Gemini/Antigravity harness should get an unattended worker loop like tools/workers.py, and how it would run headless.'
status: draft
task_state: open
priority: 9
size: S
depends_on: [/tasks/worker-followups.md]
touches: [.okf/tasks/workers-smoke-blocked.md]
tags: [workflow, sessions, automation, test]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T13:00:00Z
---

# Unattended workers for Antigravity?

## Goal
[Unattended worker supervisor](/tasks/worker-supervisor.md) runs Claude Code headless. `GEMINI.md` describes a second harness (Antigravity on WSL). Should it get the same loop? That depends on whether the user runs Antigravity unattended at all and which command starts a headless, one-prompt Antigravity session on their machine: neither is in the repo. Read `GEMINI.md` and `tools/workers.py`, write down what a Gemini worker loop would need, and get the open points answered.

## Done when
Either the questions are answered and the work is planned, or the questions are written down for the user.
