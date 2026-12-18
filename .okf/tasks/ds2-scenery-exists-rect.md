---
type: task
title: 'DS2 Exists("DS<oid>"[rect]) on a scenery object is always false'
description: 'Box tests on an object that is only an info point (no actor, e.g. 1002 in D2RG33: 83 Exists("DS1002"[2928.0.6144.4704]) lines) can never match, since no actor carries its name. Fold them with bafbuild.scenery_ids and the placement position, as the presence guard now is.'
status: draft
task_state: in-progress
parent: ds2-info-point-object-guard
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 Exists("DS<oid>"[rect]) on a scenery object

**Opened (agent, 2026-12-10):** from [ds2-info-point-object-guard](/tasks/ds2-info-point-object-guard.md). That task made "is object N in this region" a constant for fixed scenery objects (`bafbuild.scenery_ids`, `core.scenery_of`). A different test on the same kind of object still reads an actor by name: D2RG33.baf has 83 `Exists("DS1002"[2928.0.6144.4704])` lines (70 positive, 13 negated), and object 1002 is placed only as an info point (`Obj1002_*` in D2RG33.yaml, no actor). `Exists` finds no actor called DS1002, so those paths never run.

**Justification:** the same always-false bug as the parent, in another trigger form; it blocks whatever D2RG33's script does when 1002 is inside that box.

## Leads
- Find the formula that writes `Exists("DS<oid>"[rect])` (grep core.py / actions.py for `Exists(`), and when `core.scenery_of` holds, compare the object's placement (ETAB position, as `object_points`) with the rect statically.
- Check the other object ids that appear in such tests (DS66, DS139, DS445, DS2505, DS277, ...): most are actors or sensor hosts and are fine.

## Done when
D2RG33's 1002 box tests fold to constants for its placement, and a scenario shows the branch that needs 1002 in the box running.
