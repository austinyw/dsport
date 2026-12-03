---
type: task
title: 'Local resets that shared_resets leaves inline'
description: 'After handler-local-resets 18,997 local-reset lines remain in the BAF; find which handlers keep them (one block, conditions not proven to cover, mixed dialog paths) and whether more can go.'
status: draft
task_state: done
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

Result: most were handlers whose paths only partly start a dialog; the entry block now has the OR of the path conditions: reset lines 19,384 -> 11,331, BCS -4.7%.

## Context
- [handler-local-resets](/tasks/handler-local-resets.md) moved the resets that lead every unit-0 path into one `Continue()` entry block (`bafbuild.shared_resets`; [translator internals](/translation/translator-internals.md), "Shared local resets"): 28,020 -> 18,997 reset lines, BCS -5.3%.
- Not shared by design: handlers with one block (nothing to share), path conditions whose OR `covers` cannot prove (more than 12 literals, or related literals such as `Global("X",0)` / `Global("X",1)` taken as independent), `dlg_guard` handlers where only some paths start a dialog, and the gain threshold.

## Approach
Count the remaining reset lines per reason (a debug counter in `shared_resets`, or a script over `work/ds1/merged/baf`). Only worth more work if one reason holds most of them; e.g. dropping resets of locals a path writes before it reads, or a cover check that knows `Global` values are exclusive.

## Done when
The remaining resets broken down by reason in this file; any further change measured (BCS before/after) with all scenarios passing.

## Result (2026-12-03)
Breakdown of the remaining resets before the change (a temporary per-reason counter in `shared_resets`; DS1 build, 19,384 reset lines in `work/ds1/merged/baf`, a little more than the 18,997 of the earlier build):

| reason | lines | handlers |
|---|---|---|
| `dlg_guard`, only some paths start a dialog | 11,100 | 101 |
| one block | 2,235 | 237 |
| `covers` gives up (> 12 literals) | 1,303 | 18 |
| too little gain | 833 | 117 |
| paths do not cover every case | 605 | 11 |
| not leading resets of a unit 0 (resume units, mid-path) | ~3,300 | |

The mixed-dialog reason held most, so the entry block's condition is now the OR of the path conditions, each with the `dialog_wait` lines when it starts a dialog (CNF through `to_triggers`); when the paths cover every case it is just the wait (or nothing). This also takes the no-cover and too-many-literals cases. `covers` evaluates the `Global`/`GlobalGT`/`GlobalLT` literals of one variable together (constants and their neighbours), so exclusive values count, and its limit is now 2^12 rows instead of 12 literals.

Measured (DS1, `build_game.py ab`): reset lines 19,384 -> 11,331; all BCS 19,978,721 -> 19,035,362 B (-4.7%); entry blocks in 157 -> 201 scripts; 125/125 scenarios pass. An intermediate step (mixed dialogs only when the paths cover) gave 16,883 lines / 19,773,038 B.

Left: one block 2,235 (237 handlers), too little gain 833 + 934 (the OR condition costs lines too, 35 handlers), CNF too big 2,146 (8 handlers), and ~5,200 lines that are not leading unit-0 resets: follow-up [handler-local-resets-nonlead](/tasks/handler-local-resets-nonlead.md).
