---
type: task
title: 'Remaining REQUEST codes'
description: 'Map the other GPL REQUEST codes (rest, activate, set state, coordinate place, set quantity, ...).'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Remaining REQUEST codes

## Goal
Each REQUEST code used in DS1 maps to IE actions or is documented as out of scope.

## Context
Code table: `ref/opends/tools/gpl-disasm/syms/requests.toml` and gpl-vm.md (0x22 Request).

## Done when
The "other REQUEST codes" TODO group is gone or explained.

## Depends on
- Nothing: this task can start now.
