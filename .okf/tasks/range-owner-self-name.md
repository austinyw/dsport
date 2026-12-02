---
type: task
title: 'Treat the owner''s own name as Myself in RANGE'
description: 'RANGE(gname[5], name(-2013)) in DS2013''s own script still raises "RANGE between objects the owner is not one of": obj_ref gives "DS2013", not Myself.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/range-party-distance-port.md]
touches: [tools/translate/core.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Treat the owner's own name as Myself in RANGE

## Goal
A RANGE whose side is the script owner named by `name(-oid)` translates like the `Myself` case.

## Context
- Seen while tracing range-party-distance-port: `'Player1' '"DS2013"' < 10` with `env['_owner'] == (2013, True)` (an actor host) fell through to the raise. In `core.range_formula`, map `"DS<owner oid>"` to `Myself` when `env['_owner'][1]` is true (an actor host; area hosts have no position).
- Other leftovers from the same trace (the raise site, not mirrored): RANGE(gname[5], gname[7]) in area-owned handlers (42 lines), RANGE(gname[6], gname[7]) (20), RANGE(gname[12], name(-191)) owned by 191/192 (24), RANGE(name(-55), name(-55)) (same object both sides, 5). Decide per kind whether each needs its own task.

## Done when
`grep -rh "RANGE between" work/ds1/src/baf | grep -c 2013` is 0 after a build and all scenarios pass.
