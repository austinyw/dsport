---
type: task
title: 'Local resets that shared_resets leaves inline'
description: 'After handler-local-resets 18,997 local-reset lines remain in the BAF; find which handlers keep them (one block, conditions not proven to cover, mixed dialog paths) and whether more can go.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/handler-local-resets.md]
touches: [tools/translate/bafbuild.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:30:00Z
---

# Local resets that shared_resets leaves inline

## Goal
Know why the remaining GPL local resets stay inline, and share or drop the ones that can go.

## Context
- [handler-local-resets](/tasks/handler-local-resets.md) moved the resets that lead every unit-0 path into one `Continue()` entry block (`bafbuild.shared_resets`; [translator internals](/translation/translator-internals.md), "Shared local resets"): 28,020 -> 18,997 reset lines, BCS -5.3%.
- Not shared by design: handlers with one block (nothing to share), path conditions whose OR `covers` cannot prove (more than 12 literals, or related literals such as `Global("X",0)` / `Global("X",1)` taken as independent), `dlg_guard` handlers where only some paths start a dialog, and the gain threshold.

## Approach
Count the remaining reset lines per reason (a debug counter in `shared_resets`, or a script over `work/ds1/merged/baf`). Only worth more work if one reason holds most of them; e.g. dropping resets of locals a path writes before it reads, or a cover check that knows `Global` values are exclusive.

## Done when
The remaining resets broken down by reason in this file; any further change measured (BCS before/after) with all scenarios passing.
