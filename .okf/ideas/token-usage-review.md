---
type: idea
title: 'Review token-heavy tasks'
description: 'Periodically review which kinds of tasks are heavy on token usage and rework them into tool calls that use the local processor.'
status: draft
idea_state: accepted
tasks: [/tasks/token-usage-review.md]
tags: [tools]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Review token-heavy tasks

Periodically review which kinds of tasks are heavy on token usage and rework them into tool calls that use the local processor. If the cause is how the user prompts (e.g. asking to read large files), say so.

## Tasks
- [Review token-heavy work](/tasks/token-usage-review.md)
