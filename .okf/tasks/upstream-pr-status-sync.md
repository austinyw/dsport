---
type: task
title: 'Check opened upstream PRs #2589/#2594 and mark their tasks done'
description: 'Check that GemRB issue #2593 and PR #2594 (EFX configure order) match the drafts and the local commit, and that #2589/#2590 (music channels) are open; set upstream-efx-configure-order and upstream-music-channels to done.'
status: draft
task_state: done
priority: 5
size: XS
depends_on: []
touches: [.okf/tasks/upstream-music-channels.md, .okf/tasks/upstream-efx-configure-order.md, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Check opened upstream PRs and mark their tasks done

## Goal
The board shows upstream tasks as done once the user has opened their PR (user, 2026-12-02: "if the MR is in place then the issue should be set to done").
Result: both tasks done; the PR #2594 / issue #2593 links were added to [GemRB reference](/reference/gemrb-reference.md).

## Findings (2026-12-02)
- #2594 / #2593: the texts match `D:\Downloads\gemrb\pr-text\*-efx-configure-order.md`. The PR head `2e08c98df` equals the local `pr-efx-configure-order`, with 4 files as committed. SonarCloud passed. Actions `action_required` (first-time contributor approval), AppVeyor pending. One small inaccuracy, left as is: the PR says the fixed `config.h` differs from master's "only in" the two defines, but the install paths differ too, because the two builds had different names.
- #2589 / #2590: open, no reviews. The PR commits are the 3 local ones. The task was still `in-progress` although its notes already said done.
