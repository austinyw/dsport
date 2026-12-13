---
type: task
title: 'DS1: RAND with a comparison as its argument (5 sites)'
description: 'Find how DSUN.EXE evaluates `ACCUM <= RAND(4 > 2)` (the disassembler puts the comparison inside RAND) and translate the 5 sites left as "condition on command RAND".'
status: draft
task_state: proposed
parent: gap-cond-get-status
priority: 6
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1: RAND with a comparison as its argument

**Opened (agent, 2026-12-12):** from [gap-cond-get-status](/tasks/gap-cond-get-status.md), which translated `RAND(m) op c` and a bare `IF(RAND(m))` but left these 5 sites (all "condition on command RAND; assumed true").

## Context
- The listings show the comparison inside RAND's argument: GPL 84@0x19a9 `RAND(9 < 3)`, GPL 164@0x0266 `RAND((5) < 2)`, GPL 215@0x04ae `RAND(4 > 2)`, GPL 138@0x056b `RAND(30 < lnum[3])`, plus GPL 5@0x070f. Every other RAND test is written `(((RAND(99)))) < 50`, with RAND closed first.
- Read literally, `RAND(4 > 2)` is `RAND(1)` (0 or 1); read as `RAND(4) > 2` it is a 40 % chance. The text around them reads like a chance (GPL 84: "7,000? Hmmm.... I must be delirious ... Fine. I agree").

## Approach
1. Check DSUN.EXE's RAND handler (how far its argument parse reads: one operand or a whole expression; see the dsun-exe reference) or the vendored parser's rule for it.
2. Translate by what the exe does (`rand_test` in `core.py`), with a scenario for one site.

## Justification
5 conditions are assumed true, so those lines and outcomes always happen (GPL 84: the haggler always agrees).
