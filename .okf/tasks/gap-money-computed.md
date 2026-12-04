---
type: task
title: 'DS1 translation gap: CHANGE_MONEY and xp awards of a computed amount (14 sites)'
description: 'CHANGE_MONEY(lbignum/lnum) 11 and computed xp 3.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: computed money and xp

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `money change not static` 11: `CHANGE_MONEY(lbignum[0])` 8 (G1570001 `159@0x06b2`), `lnum` 2, `lbignum * -1` 1. `xp award not static` 3.
- GemRB has `GivePartyGoldGlobal(var, scope)` / `TakePartyGold`; a mirrored variable can feed the Global form.

## Approach
1. Mirror the lbignum/lnum in a global and use `GivePartyGoldGlobal`; a negative amount needs `TakePartyGold` per constant or a sign branch.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
