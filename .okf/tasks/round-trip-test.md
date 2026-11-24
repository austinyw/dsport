---
type: task
title: 'Round-trip test'
description: 'Plaintext-pipeline step 4: extract → compile → decompile/compare round trip.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/installer-stage-split.md]
touches: [tools/ (new test script)]
tags: [pipeline, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Round-trip test

## Goal
Prove the sources fully describe the output.

## Done when
A script reports zero differences for DS1.

## Depends on
- [Stage A/B split and install.py](/tasks/installer-stage-split.md)
