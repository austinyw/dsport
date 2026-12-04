---
type: task
title: 'DS1 translation gap: assignments not expressible (257 sites), SET(lflag, SEARCH) first'
description: 'Second-biggest DS1 todo group. 55 sites are `SET(lflag[N], SEARCH(N))`; then variable-to-variable copies (lnum = gnum/gname, gnum = gname) and REQUEST results.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: assignments not expressible

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `assignment not expressible`: 257 distinct sites; the statement is dropped.
- Variants: `SET(lflag[N], SEARCH(N))` 55 (rgn07 G2110001 `213@0x0001`); `SET(lnum[N], gname[N])` 18 (rgn03 G0690001 `72@0x1d7a`); `SET(gnum[N], REQUEST(N, gname[N], N, N))` 18 (rgn05 D1RG05.baf `GPL99@0x0532`); `SET(lnum[N], gnum[N])` 13 (rgn03 DS116.baf `GPL206@0x0107`); `SET(lnum[N], RANGE(...))` 13; `SET(gnum[N], gname[N])` 12.
- DS2 has the count form of SEARCH as [ds2-search-count-vars](/tasks/ds2-search-count-vars.md): share the mechanism.
- Fixes a second group too (added by [ds1-translator-gaps](/tasks/ds1-translator-gaps.md), 2026-12-04): `condition: lflag[N] holds a value the engine computed` 22 sites (61 lines) test these flags: GPL 212/213 (`SET(lflag[N], SEARCH(32766))`, 48 lines, G2110001 `213@0x006d`) and GPL83 (`SET(lflag[0], gflag[345])`, 6 lines). Once the assignment translates, the conditions do too.

## Approach
1. `SET(flag, SEARCH(n))`: a party-has-item check stored in a variable, i.e. a `PartyHasItem`-guarded `SetGlobal` pair.
2. Copies between numeric variables: GemRB scripts have no variable-to-variable copy, so look for the IE idiom (`IncrementGlobal` loops, or a `SetGlobalTimer`-free override action) before writing one; list the options in the task if none fits.
3. One scenario per mechanism added.

## Done when
The SEARCH variant and at least one copy variant are translated, with the group's before/after count in the result line, scenarios passing and `harness.py --all` passing.
