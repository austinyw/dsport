---
type: task
title: 'Register the existing live GemRB server for Codex'
description: 'Register the existing live GemRB server for Codex for dsport.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/codex-harness-notes.md]
touches: [.codex/config.toml, CODEX.md]
verify_none: Project tooling or documentation only, no translated behaviour changes
tags: [process, codex]
generated:
  by: codex
  at: 2026-12-16T20:00:00Z
---

**Result** codex mcp get showed the enabled main checkout stdio server. Its headless protocol and game selftest passed.
