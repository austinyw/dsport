---
type: task
title: 'GPL local resets outside the unit-0 entry'
description: 'After handler-local-resets-rest about 5,200 of the 11,331 local-reset lines are not leading resets of a handler unit 0 (resume units, mid-path, other script kinds); find where they are and whether any can go.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/handler-local-resets-rest.md]
touches: [tools/translate/bafbuild.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# GPL local resets outside the unit-0 entry

## Goal
Know where the ~5,200 local-reset lines that `shared_resets` never sees come from, and drop or share the ones that can go.

## Context
- [handler-local-resets-rest](/tasks/handler-local-resets-rest.md), "Result": 11,331 `SetGlobal("L<chunk>[FNB]<nn>","GLOBAL",0)` lines left in `work/ds1/merged/baf`; the unit-0 leading resets account for ~6,150 (one block 2,235, too little gain 1,767, CNF too big 2,146). The rest are elsewhere: resume units (`units_baf` uid > 0), resets after other actions in a path, or scripts not built through `units_baf`.
- [translator internals](/translation/translator-internals.md), "Shared local resets".

## Approach
Count reset lines by where they stand (a temporary counter, or a script over the BAF: unit-0 block vs `resume point` block vs other). A reset of a local the path writes before it reads, or never reads, can go (`InitBuilder.fresh_locals`, `keep_read_resets`).

## Done when
The breakdown in this file; any change measured (reset lines, BCS bytes before/after) with all scenarios passing.
