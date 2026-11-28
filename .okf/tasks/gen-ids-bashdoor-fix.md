---
type: task
title: 'Malformed BashDoor line in action.ids'
description: 'gen_ids.py writes a malformed BashDoor(''0'':Object*) line (baf.py skips it).'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/gen_ids.py, gemrb/override/action.ids]
tags: [ids]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Malformed BashDoor line in action.ids

## Goal
action.ids has a valid BashDoor signature.

## Done when
Regenerated ids; baf_roundtrip passes.

## Depends on
- Nothing: this task can start now.

## Result (2026-11-28)
- The `'0'` came from IESDP itself: `_data/actions/148.yml` gives BashDoor's Object param `type: '0'` (a typo for `o`; the only quoted or non-letter type among 1,408 params). `gen_ids.parse_yml` now strips quotes from values and maps type `0` to `o`. Regenerated `action.ids`: one line changed, `148 BashDoor(O:Object*)`. `baf_roundtrip` passes.

## Lessons
- A malformed generated line can be the source data's fault: check the input file before the generator.
