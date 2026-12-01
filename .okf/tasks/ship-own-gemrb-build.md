---
type: task
title: 'Run our own GemRB build instead of the downloaded binary'
description: 'Decide whether dsport runs and ships its own GemRB build (b33f0e7 plus our fixes) and delete the downloaded win32 binary.'
status: draft
task_state: needs-user
priority: 3
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/paths.py, tools/install.py]
tags: [gemrb, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Run our own GemRB build instead of the downloaded binary

## Goal
`DS_GEMRB` defaults to our build (`gemrb-build\ship-install`) and the downloaded binary is gone, so there is one GemRB on disk.

## Question for the user
- Switch to our build of the same commit (no behaviour change, debug symbols) and delete the binary?
- Later, carry our own fixes on a `ship` branch (e.g. the fullscreen fixes before upstream merges them), or only ever ship unmodified upstream commits?
- End users of the port need a GemRB too: our build, or tell them to get an official release (which lacks our fixes until upstream merges them)?

## Done when
The user has decided; if yes, paths default to our install, the suite passes, and the binary is deleted (after the user confirms the delete).
