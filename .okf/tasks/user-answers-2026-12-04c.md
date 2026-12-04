---
type: task
title: 'User answers 2026-12-04: inbox listing command, bout pacing without a pinned seed'
description: 'Adds a --proposed listing to followup-inbox and rewrites bout-pacing-seeded, whose pinned-seed plan cannot work on stock GemRB.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/followup-inbox.md, .okf/tasks/bout-pacing-seeded.md]
tags: [workflow, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T06:50:00Z
---

# User answers 2026-12-04 (third round)

**Result:** done.
- The user asked how to list the inbox: [followup-inbox](/tasks/followup-inbox.md) now requires `okf_tasks.py --proposed` (and a count in the summary line), not only a board section.
- [bout-pacing-seeded](/tasks/bout-pacing-seeded.md) assumed a scenario `"seed"` reproduces the dice. It does not: stock GemRB seeds from the clock and the harness only skips rolls; a real seed hook was declined (harness-rng-pin, upstream-rng-seed, closed 2026-12-04). The task now checks pace in a way dice cannot break. The slug is kept.
