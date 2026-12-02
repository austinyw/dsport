---
type: task
title: 'RANGE between two non-party creatures, neither the owner'
description: 'RANGE(name(-A), name(-B)) op n where neither side is the owner or the party still raises "RANGE between objects the owner is not one of" (133 TODO lines in the DS1 BAFs, e.g. GPL 17@0x036b, lever 2268).'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:00:00Z
---

# RANGE between two non-party creatures, neither the owner

## Goal
Conditions like `RANGE(name(-260), name(-55)) < 10` (GPL 17@0x036b, after the lever 2268 guard rename) translate instead of skipping their body.

## Context
- Found by [other-id-assignment](/tasks/other-id-assignment.md): after `gname[8]` is a known guard, `RANGE(gname[8], name(-55)) < 10` becomes `RANGE(name(-260), name(-55))`, still a TODO (`grep -c "owner is not one of" work/ds1/merged/baf/*.baf` sums to 133 on 2026-12-02).
- [range-party-distance-port](/tasks/range-party-distance-port.md) solved party-to-creature with a mirror global kept in the creature's CRE script (route A). A creature pair could use the same idea: A's script keeps a global set by `Range("DS<B>", n)`; check the sites first to see how many distinct pairs and thresholds there are.
- Related: [range-owner-self-name](/tasks/range-owner-self-name.md) (the owner's own name).

## Done when
A scenario shows one creature-pair RANGE body run (GPL 17@0x036b if 55 is reachable in D1RG1D), and the TODO count drops.
