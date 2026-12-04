---
type: task
title: 'DS1 translation gap: field comparisons on the active PC and gname[7] (33 sites)'
description: '`(special 37).95` (active PC field 95) 25 sites and `(special 39).74 == 4` 3; find the fields and map them.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: field comparisons

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- Group `condition: field comparison (...)` 33 sites: `(special 37).95` compared with 2..6 25 (rgn1A D1RG1A03.baf `GPL28@0x04a9`), `(special 39).74 == 4` 3, `(special 38).86 == 0` 2, `(special 37).28 > lnum[0]` 2, `(special 37).21 == 2` 2.
- Field notes: [object-field-conditions](/tasks/object-field-conditions.md) (done) and `.okf/reference/ds2-field-map.md`.

## Approach
1. Identify field 95 (and 74, 86, 28) of a creature record.
2. Map to the IE stat trigger on the active PC, as the other active-PC mappings do.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
