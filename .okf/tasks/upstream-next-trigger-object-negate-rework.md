---
type: task
title: '#2616 round 1, option B: honour TF_NEGATE for an unresolved NextTriggerObject'
description: 'Only if the user picks option B in upstream-next-trigger-object-review: Trigger::Evaluate returns flags & TF_NEGATE when the senderObject is not found; test before/after on the demo, rebase, lint, review, update reply and the stacked -text branch.'
status: draft
task_state: proposed
priority: 2
size: S
parent: upstream-next-trigger-object-review
depends_on: [/tasks/upstream-next-trigger-object-review.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# #2616 round 1, option B

See "Findings" and "Questions for the user" in [upstream-next-trigger-object-review](/tasks/upstream-next-trigger-object-review.md) and option B in `D:\Downloads\gemrb\pr-text\reply-2616-round1.md`.

## Do
- In `pr-next-trigger-object` (`D:\Downloads\gemrb\gemrb-wt\pr-next-trigger-object`), `Trigger::Evaluate`: `if (!Sender) return flags & TF_NEGATE;`.
- Verify for real (gemrb-upstream-mrs.md, "Everything verified for real"): on the stock demo, a block `NextTriggerObject("NoSuchCreature") !False()` before (does not fire) and after (fires).
- Rebase onto upstream/master, `tools/upstream_check.py lint` exit 0, `/code-review medium <target>`, rebase `pr-next-trigger-object-text` onto it, push script for the user in [upstream-next-trigger-object-review-submit](/tasks/upstream-next-trigger-object-review-submit.md).