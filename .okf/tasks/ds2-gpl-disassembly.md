---
type: task
title: 'DS2 GPL disassembly'
description: 'DS2 GPL disassembles 258/350 chunks; fix the rest before Phase 5.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/gpl.py, tools/gplir.py, tools/vendor/gpl_parser.py]
tags: [ds2, gpl]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# DS2 GPL disassembly

## Goal
350/350 DS2 chunks disassemble.

Result (2026-11-27): 349 clean + GPL 37, which ends in bytecode DS2's own interpreter rejects (known abort, see [GPL script translation](/translation/gpl-script-translation.md)). Cause of the other 91: DS2 keeps SEARCH field types in OBJEX.GFF FNFO 2, not GPLX.

## Done when
The disassembly report shows no failures.

## Depends on
- Nothing: this task can start now.
