---
type: task
title: 'Giant area scripts'
description: 'D1RG2A.BCS is 2.77 MB (D1RG0B 1.8, D1RG1D 1.4, D1RG0A 1.2 MB); find what bafbuild.py emits that makes them so big and shrink them.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T17:00:00Z
---

# Giant area scripts

## Goal
Area scripts that are a small fraction of their current size, with the same behaviour, so first area entry is fast on the stock GemRB binary too.

## Context
- [Profiling with Tracy](/reference/tracy-profiling.md): parsing D1RG2A.BCS (3378 blocks, 2.77 MB; BAF 2.15 MB with 1689 `IF`s) is 2.1 s of the 2.3 s area load. Every harness run pays it, because a new game starts in D1RG2A before the scenario moves to its area.
- Candidates to check: blocks repeated per unit or per trigger expansion, long OR expansions, init blocks that could run from one shared script, and long variable names (every BCS object line is written out in full).
- Engine-side fix: [Buffered BCS loading](/tasks/bcs-buffered-read.md). Both help, and they are independent.

## Done when
The largest area BCS files are measured before and after, all scenarios pass, and a Tracy or harness timing shows the faster first entry.

## Depends on
- Nothing.
