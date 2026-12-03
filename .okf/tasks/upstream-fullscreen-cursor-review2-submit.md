---
type: task
title: 'Push PR #2596 review round 2 and reply'
description: 'The user force-pushes the amended pr-upstream-fullscreen-cursor and answers lynx on the Point comment; a short session records it.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-fullscreen-cursor-review2.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# Push PR #2596 review round 2 and reply

Second half of [upstream-fullscreen-cursor-review2](/tasks/upstream-fullscreen-cursor-review2.md).

## Steps
0. Done 2026-12-03: the user ran the `--fg` probe. It found a 1 px drift per round trip, fixed in [upstream-fullscreen-cursor-rounding](/tasks/upstream-fullscreen-cursor-rounding.md) (head `39058288f`); the rerun held `game (100, 500)` on every line.
1. Run the force-push in `D:\Downloads\gemrb\pr-text\push-review-fixups.ps1` (lease on `b98d1add4`).
2. Reply to lynx's inline Point comment from `D:\Downloads\gemrb\pr-text\review-replies-2594-2596.md`.
3. A short session checks the pushed head, records it in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Outcome (2026-12-03)
The user force-pushed: `origin/pr-upstream-fullscreen-cursor` and PR #2596's head are `39058288f`, equal to the local branch (round 2 + rounding). The reply to lynx's Point comment is posted (inline, 21:28Z). SonarCloud gate passed; GitHub no longer reports a conflict (`unstable`: only the known style-check failure). Recorded in [GemRB reference](/reference/gemrb-reference.md).
