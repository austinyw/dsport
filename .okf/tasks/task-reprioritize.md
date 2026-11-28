---
type: task
title: 'Re-rank open tasks by real priority'
description: 'User request (2026-11-28): reorder the P2-P7 tasks by what really matters; applied as proposed.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/tasks/]
tags: [workflow, tasks, planning]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T18:00:00Z
---

# Re-rank open tasks by real priority

## Goal
The user asked to reorder the open P2-P7 tasks by real priority. Result: priorities rewritten as proposed and accepted ("apply it as is").

## Scale used (user-approved, 2026-11-28)
- **P1**: breaks play or tests now (failing scenario, black screen in the opening bout).
- **P2**: game logic that stalls quests or cuts content (save/load init, clock waits, OTHER, TRANSFORM, talk range, skill checks, sight/attack triggers, RAND arithmetic), plus session tooling and the needs-user display/perf decisions.
- **P3**: important but not blocking (music and sound, chargen, cinematics, adjacency, toggle scenery, the harness gaps that cost most, token review).
- **P4**: test tooling, size and speed (other harness features, journal, block-sight, oversized dialogs/scripts/minimaps, profiling, walk/jog, installer resolution).
- **P5**: polish and nice-to-have (record/replay harness, debugmode, store window polish, start menu, portrait switching, palettes, gender tags, difficulty options).
- **P7**: portability and the upstream patch, unchanged. `later` epics unchanged.

New tasks: rank them on this scale; playing DS1 through to the end comes before look and feel.

## Done when
Every listed task carries its new priority and the board is regenerated.

## Depends on
- none
