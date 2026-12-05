---
type: task
title: 'Push #2620 round 1'
description: 'The user force-pushes the #2620 round-1 rework and posts the reply prepared by upstream-bcs-null-response-set-review; a short session checks it and records it.'
status: draft
task_state: done
priority: 2
size: XS
depends_on: [/tasks/upstream-bcs-null-response-set-review.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Push #2620 round 1

Second half of [upstream-bcs-null-response-set-review](/tasks/upstream-bcs-null-response-set-review.md). That task sets this one `needs-user` with the script and texts.

## For the user (2026-12-05)
Run `D:\Downloads\gemrb\pr-text\submit-2620-round1.ps1` (PowerShell). It force-pushes `pr-bcs-null-response-set` (`debb64df5`, lease on the pushed `8a9b02ae3`), sets the PR title to `ReadResponseBlock: reject a block without a condition or response set` and the body to `pr-bcs-null-response-set-2.body.md`, and posts `reply-bcs-null-response-set-1.md`. Read the reply first if you want to word it yourself.

Afterwards a short session: check the pushed head, title, body and comment against the files, run `tools/upstream_check.py sonar 2620` once the analysis ran, record it in [GemRB reference](/reference/gemrb-reference.md) (#2620 line), set this `done`. The stacked `pr-bcs-truncated-eof` (now on `debb64df5`) stays unpushed until its own submit task.

**User (2026-12-05):** ran the script. Checked: #2620 head is `debb64df5`, title "ReadResponseBlock: reject a block without a condition or response set". Open for the short check session above.

**Check (2026-12-05):** head `debb64df5`, title, body (`pr-bcs-null-response-set-2.body.md`) and reply (`reply-bcs-null-response-set-1.md`, posted 09:05) all match; `upstream_check.py sonar 2620`: gate OK, 0 issues, 0 hotspots. Recorded in GemRB reference (#2620 line).
