---
type: task
title: 'DS1 translation gap: BITSNOOP conditions (53 sites)'
description: 'Conditions on BITSNOOP outside the class-mask form that skill-checks.md maps: 121 lines assumed true, 10 bodies skipped.'
status: draft
task_state: in-progress
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: BITSNOOP conditions

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- Group `condition: condition on command BITSNOOP`: 53 sites (36 in regions, 17 only in script dialogs); by script GPL 186 24 lines, 39 18, 179 12, 188 9, MAS114 8.
- Example: G0880001 `GPL 88@0x0b67 IF(2927)`, assumed true.
- Already mapped: `BITSNOOP(obj.71.17, mask)` class tests ([skill-checks](/decisions/skill-checks.md), "Mapping"). The reports do not print the BITSNOOP arguments: print them from the translator or a GPL listing.

## Approach
1. List the BITSNOOP operands (field, mask) per site.
2. Map the flags that have an IE equivalent (state bits; bit tests of a mirrored gflag/gnum as `BitCheck`-style triggers).
3. Record the rest as not expressible with the reason.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
