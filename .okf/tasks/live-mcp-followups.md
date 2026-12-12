---
type: task
title: 'File the follow-ups of gemrb-live-mcp (workers, usage review, build survey and speedups)'
description: 'Board-only task: files the six follow-ups the user approved after the gemrb-live-mcp pilot and the build-speed question.'
status: draft
task_state: done
parent: gemrb-live-mcp
priority: 4
size: XS
touches: [.okf/tasks/]
verify_none: task files only, no build input, test or run tool
tags: [board]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# File the follow-ups of gemrb-live-mcp

User (2026-12-12): "file all 6", for the proposals made after [gemrb-live-mcp](/tasks/gemrb-live-mcp.md) and the
question about speeding up GemRB's build.

Filed:
- [workers-gemrb-live](/tasks/workers-gemrb-live.md) (P4): workers can use the `gemrb-live` server.
- [gemrb-live-usage-review](/tasks/gemrb-live-usage-review.md) (P5): after 30 worker runs (and the worker task),
  review use and decide on extensions.
- [build-time-usage-survey](/tasks/build-time-usage-survey.md) (P4): how often and how long each build runs.
- [gemrb-pr-shared-build-dir](/tasks/gemrb-pr-shared-build-dir.md) (P6, after the survey): one incremental build
  folder for upstream PR worktrees.
- [ship-nogl-sdlvideo-only](/tasks/ship-nogl-sdlvideo-only.md) (P7, after the survey): build only SDLVideo for
  `ship-nogl`.
- A "Known before starting" note in
  [difficulty-smarter-enemies-more-build](/tasks/difficulty-smarter-enemies-more-build.md) (bow placement for tactic 11),
  instead of a separate task.
