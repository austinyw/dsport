---
type: task
title: 'Push #2616 round 1'
description: 'The user pushes the #2616 round-1 rework (if any) and posts the reply prepared by upstream-next-trigger-object-review; a short session checks it and records it.'
status: draft
task_state: needs-user
priority: 2
size: XS
depends_on: [/tasks/upstream-next-trigger-object-review.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Push #2616 round 1

Second half of [upstream-next-trigger-object-review](/tasks/upstream-next-trigger-object-review.md).

## For the user
Nothing to push (option A, confirmed on BG2:EE). Post the text below the `---` in `D:\Downloads\gemrb\pr-text\reply-2616-round1.md` as a reply to lynx's inline comment on `gemrb/core/GameScript/GameScript.cpp` line 2096 in https://github.com/gemrb/gemrb/pull/2616/files.

## Then (short session)
Check the reply is on GitHub (`gh api repos/gemrb/gemrb/pulls/2616/comments`), record it in the #2616 line of [GemRB reference](/reference/gemrb-reference.md), set done.
