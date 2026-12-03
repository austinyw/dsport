---
type: task
title: 'Treat the owner''s own name as Myself in RANGE'
description: 'RANGE(gname[5], name(-2013)) in DS2013''s own script still raises "RANGE between objects the owner is not one of": obj_ref gives "DS2013", not Myself.'
status: draft
task_state: done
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

**Result (2026-12-02):** the 5 `RANGE(gname[5], name(-2013))` raises were not in an actor host: they sit in the USEWITH handlers of info point 2013 (`D1RG270E`, area-hosted, `_owner[1]` false). `core.range_formula` now folds `RANGE(party, clicked object) op n` in a click handler (`_click_owner`) to a constant when the comparison gives the same answer at 0 and 1 DS cell, the same assumption as `nextto_formula` (the PC walked up to the object). It also maps an actor host's own `"DS<oid>"` to `Myself`, as the task asked. 2013 raises 5 → 0, all RANGE raises 133 → 121. Other leftovers: name/name pairs are [range-creature-pair](/tasks/range-creature-pair.md); `gname[5]`/`gname[6]` vs `gname[7]` (58 lines) filed as [range-gname7-area-handlers](/tasks/range-gname7-area-handlers.md).

## Context
- Seen while tracing range-party-distance-port: `'Player1' '"DS2013"' < 10` with `env['_owner'] == (2013, True)` (an actor host) fell through to the raise. In `core.range_formula`, map `"DS<owner oid>"` to `Myself` when `env['_owner'][1]` is true (an actor host; area hosts have no position).
- Other leftovers from the same trace (the raise site, not mirrored): RANGE(gname[5], gname[7]) in area-owned handlers (42 lines), RANGE(gname[6], gname[7]) (20), RANGE(gname[12], name(-191)) owned by 191/192 (24), RANGE(name(-55), name(-55)) (same object both sides, 5). Decide per kind whether each needs its own task.

## Done when
`grep -rh "RANGE between" work/ds1/src/baf | grep -c 2013` is 0 after a build and all scenarios pass.
