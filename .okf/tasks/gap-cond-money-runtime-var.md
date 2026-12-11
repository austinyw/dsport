---
type: task
title: 'Translation gap: party money compared with a variable set at runtime (from gname[10] or arithmetic)'
description: 'Money tests against variables that are not constant-only (DS1 GPL 24/65, DS2 GPL 46/54/144/157/229/230) stay TODO after gap-cond-money-computed.'
status: draft
task_state: proposed
priority: 4
size: S
parent: gap-cond-money-computed
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T05:00:00Z
---

# Gap: money compared with a runtime variable

**Opened (agent, 2026-12-11):** follow-up of [gap-cond-money-computed](/tasks/gap-cond-money-computed.md), which handles variables that only ever hold a few constants (`core.scan_var_values`).

## Context
- DS1: S024xxxx `GPL 24@0x0cc8 gname[10] < lbignum[0]` (lbignum[0] is also `SET(lbignum[0], gname[10])` at 0x0ccb), G0650001 `GPL 65@0x0799 gname[10] < lbignum[0]`.
- DS2: GPL 46 `gname[10] > gnum[48]` (gnum[48] changed by `WORD-=(gnum[48], lnum[0])` after `lnum[0] = gname[10]`), GPL 54 `> gnum[51]`, GPL 144 `< lnum[4]`, GPL 157 `lbignum[0] != gname[10]`, GPL 229/230 `< lbignum[0]`.
- Some may be "money changed since stored" tests (GPL 157: SET at 0x0001 then compare), which IE could express with a stored gold global (`SetGlobal` from `PartyGold` is not an action; would need a counting trick or a new action).

## Approach
1. Classify each site: a value set from `gname[10]` (snapshot), arithmetic on constants (widen VAR_VALUES to `+=`/`-=` by constants with a bounded closure), or a real runtime amount.
2. Handle the cheap classes; leave the rest documented.

## Justification
Each is a shop/bribe price check assumed true today: the party can buy with too little money (as G0880001 sold the statue for 16,000 before).

## Done when
The handled sites leave the todo reports, a scenario covers one, and `harness.py --all` (and `--all --ds2`) passes.
