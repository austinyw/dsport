---
type: task
title: 'Areas, actors and exits as plaintext sources'
description: 'Plaintext-pipeline step 2: emit area yaml + png (and actor names in .tra) in Stage A; compile the binaries in Stage B.'
status: draft
task_state: open
priority: 2
size: L
depends_on: []
touches: [tools/rgn2area.py, tools/actors.py, tools/exits.py, tools/build_game.py]
tags: [pipeline]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Areas, actors and exits as plaintext sources

## Goal
Areas can be hand-edited as text; actor names come from strings.tra instead of going straight into the TLK.

## Context
[Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md) (target layout `work/<game>/src/areas/<area>.yaml`).

## Done when
The build reproduces identical ARE/WED/TIS from the yaml sources.

## Depends on
- Nothing: this task can start now.
