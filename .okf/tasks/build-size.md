---
type: task
title: 'Build size'
description: 'The build is 1.2 GB of uncompressed TIS.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/rgn2area.py, tools/ie/formats.py, tools/plain/areasrc.py]
tags: [build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Build size

## Goal
Shrink the build (dedupe tiles, palette TIS, or BIFC/compressed resources).

Result (2026-11-27): identical TIS tiles stored once, through the WED tile lookup table: TIS 1102 MB to 468 MB, override 1.5 GB to 814 MB; all scenarios pass. Details in [IE binary formats](/conversion/ie-binary-formats.md). Follow-ups: [minimap MOS](/tasks/minimap-mos-size.md), [DLG size](/tasks/dlg-size.md), [BIFC packaging](/tasks/bifc-packaging.md).

## Done when
Build size measured before and after; areas still load.

## Depends on
- Nothing: this task can start now.
