---
type: task
title: 'Phase 5: Dark Sun 2'
description: 'Epic: port DS2, including importing characters from a finished DS1 game.'
status: draft
task_state: done
priority: 3
size: L
depends_on: [/tasks/ds2-gpl-disassembly.md]
touches: []
tags: [epic, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Phase 5: Dark Sun 2

## Goal
DS2 on the same pipeline ([idea](/ideas/ds1-character-import.md)).

**Started (user, 2026-12-03):** "agents should start picking up ds2 tasks now. it's not that 1 needs to be done before 2. 2 is more advanced, and i think some lessons learned will help shape the port of 1 to be better." DS2 runs in parallel with DS1 ([Port decisions](/decisions/port-decisions.md), "Order"). This epic stays `later` as a container; DS2 tasks must not depend on it, only on real prerequisites. The first concrete task is [ds2-build-stage-a](/tasks/ds2-build-stage-a.md). When a DS2 task finds something DS1 should do differently, file a DS1 task for it.

## Done when
Replaced by concrete tasks.

## Depends on
- [DS2 GPL disassembly](/tasks/ds2-gpl-disassembly.md)

Closed (user, 2026-12-05): epic split into real tasks; no "later" tasks remain. DS2 already runs as concrete tasks (ds2-*); psionics added as ds2-psionics.
