---
type: task
title: 'DS1 translation gap: talk triggers for objects not placed in the region (41 sites)'
description: 'CREATE_TALKTO_TRIGGER on an object that only exists after a TRANSFORM or CLONE is dropped, so talking to that creature does nothing.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: talk triggers for unplaced objects

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `talk trigger for an object not placed in this region (created by TRANSFORM/CLONE?)`: 41 sites, all `CREATE_TALKTO_TRIGGER(N, N, name(-N))` in region MAS scripts (e.g. rgn02 D1RG02.baf `MAS2@0x0093`).
- These are likely the talk handlers of creatures that appear later (a TRANSFORM target, a CLONE copy, a creature teleported in from storage region 255); without them the creature has no dialog.
- Related: TELEPORT from storage (21 sites) and CLONE placement (21 sites) in the same todo files.

## Approach
1. For a few sites, find how the object enters the region (TRANSFORM / CLONE / TELEPORT from 255) and which creature resource it becomes.
2. Attach the dialog to that creature resource (CRE dialog field) or to the spawned copy when it is created, the way placed creatures get theirs.
3. A scenario: make the object appear, talk to it, expect the dialog.

## Done when
The talk triggers attach (group before/after count in the result line), the scenario and `harness.py --all` pass. Note: `bafbuild.py` is also touched by ds2-ward-door-stairs; take this after it merges.
