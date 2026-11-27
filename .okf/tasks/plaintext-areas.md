---
type: task
title: 'Areas, actors and exits as plaintext sources'
description: 'Plaintext-pipeline step 2a: Stage A writes each area''s ARE fields (entrances, actors, exits, trigger regions, doors, containers) as work/<game>/src/areas/<AREA>.yaml; Stage B compiles the ARE.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/plain/areasrc.py (new), tools/build_game.py]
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
Areas can be hand-edited as text.

Result (2026-11-26): `tools/plain/areasrc.py` dumps every converted area (after actors, exits, dialogs, scripts and cell doors are set) to `work/ds1/src/areas/<AREA>.yaml` and compiles the AREs from those files; all 32 AREs byte-identical to the build before, 30/30 scenarios pass. Split off: the art (TIS/WED/MOS/SR/HT/LM as png) is [Area art as png sources](/tasks/plaintext-area-art.md), strings (CRE names, strrefs in the yaml) are [Area and creature strings through strings.tra](/tasks/area-strings-tra.md).

## Context
[Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md) (target layout `work/<game>/src/areas/<area>.yaml`).

## Done when
The build reproduces identical AREs from the yaml sources.

## Depends on
- Nothing: this task can start now.
