---
type: task
title: Prepare the resumable IsOverCircle submission
description: Follow the submission workflow used for GemRB PR 2683.
status: draft
task_state: done
priority: 5
size: XS
depends_on: [/tasks/upstream-isover-tile-edge.md]
touches: [.okf/tasks/upstream-isover-tile-edge-submit.md]
tags: [gemrb, upstream]
verify_none: Submission packaging only, no game changes.
---

# Prepare the resumable IsOverCircle submission

Provide the user a dated script with separate drafts. Test retries offline and leave publication to the user.

Result: Prepared pr-text\submit-2026-12-18.ps1 and .submit-2026-12-18 drafts. Simulated PR creation failure, retry and completed rerun produced one push, one issue and correct cross-links.
