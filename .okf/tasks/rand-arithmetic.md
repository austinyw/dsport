---
type: task
title: 'Arithmetic assignments with RAND'
description: 'WORD+=/LONG+= with a RAND amount (arena announcer GPL 2, 39 TODOs): split like SET v = RAND.'
status: draft
task_state: open
priority: 2
size: S
depends_on: [/tasks/rand-assignments.md]
touches: [tools/translate/actions.py]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:10:00Z
---

# Arithmetic assignments with RAND

## Goal
`WORD+=(lnum[14], RAND(1))` (26×) and `RAND(4)` (13×) in GPL 2, and `LONG+=(gbignum[4], RAND(5))` in GPL 55, are TODO "arithmetic assignment not expressible" (`actions._addsub`).

## Context
[Translator internals](/translation/translator-internals.md), "Assignments that split": `core.set_alternatives` and `set_forks` already split `SET v = RAND(m)`. An increment by RAND could split the same way into `IncrementGlobal(v,k)` cases, or use `SetGlobalRandom` plus a queued add. Note that IncrementGlobal on a runtime value makes the variable STALE (bafbuild).

## Done when
Those TODOs are gone and a scenario (or a check of the arena announcer's output) shows the cases.

## Depends on
- [Assignments from RAND, SEARCH, NAMETONUM](rand-assignments.md)
