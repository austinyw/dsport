---
type: task
title: 'Copy walk: turn only the Castle Guards near the chain, not every copy'
description: 'range-copy-loop runs the WHILE RANGE(other, name(-55)) < n walk as one pass over every DS55 copy; DS turns only copies chained within n cells of each other. Check in play whether far guards joining matters and, if so, limit the body to copies near the party.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [range-copy-loop.md]
touches: [tools/translate/bafbuild.py, tools/translate/actions.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:40:00Z
---

# Copy walk: turn only the Castle Guards near the chain, not every copy

## Goal
D1RG1D's guard walks (GPL 10@0x00f3 `< 30`, GPL 14@0x06eb `< 20`) turn only the guards a DS player would see turn.

## Context
- [range-copy-loop](/tasks/range-copy-loop.md) takes the walk's test as true and runs the body once; the body acts on every copy by name (`ActionOverride("DS55_<k>",Attack(Player1))`, `ChangeEnemyAlly`). DS walks from the first guard to the nearest other one within n cells, then from that one, and stops when none is left within n, so guards placed far away (another wing of the castle) stay put. See translator-internals "Copy walks".
- Possible approach: guard each copy's actions with its own distance to the party (the copy's script, like the RANGE mirrors `DSRG55_<r>`), approximating the chain by "within n * k of the party".

## Done when
A scenario in D1RG1D shows a guard far from the party staying neutral after the init turns the near ones, or the task records (after a look in play) that all guards turning is fine.
