---
type: task
title: 'Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour'
description: 'Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour orphan delay.'
status: draft
task_state: proposed
parent: workflow-improvement-plan
priority: 1
size: M
depends_on: []
touches: [tools/workers.py, tools/session.py]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Recover a worker immediately after its process exits, preserving task work and avoiding the two-hour orphan delay.
