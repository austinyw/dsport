---
type: task
title: 'DS1 translation gap: comparison conditions (337 sites), lflag OR-chains first'
description: 'The biggest DS1 todo group: `condition: comparison (...)`. About 120 of its sites are one pattern, `IF((lflag[a] || lflag[b] || ...) == N)`, assumed true today.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: comparison conditions

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398 (`tools/todo_summary.py ds1 --main`).

## Context
- Group `condition: comparison (...)`: 337 distinct sites, the largest in DS1.
- Biggest variants: `IF((lflag[N] || lflag[N] || ... ) == N)` with 3 to 6 flags, about 120 sites, all `assumed true` (e.g. rgn03 G0690001 `72@0x052c`, rgn05 G0880001 `88@0x034b`, rgn0B G1740001 `174@0x068e`); `IFCOMPARE(gname[N] == N)`, 27 sites, body skipped (rgn0A D1RG0A.baf `GPL99@0x000f`); `GET_LOS(...) == N`, 14 sites (see [gap-cond-get-los](/tasks/gap-cond-get-los.md)).
- An OR of local flags compared to a constant is an `OR(n)` block of `Global`/`LocalsEquals` triggers (or its negation), so the chain looks cheap.
- Same mechanism with globals (added by [ds1-translator-gaps](/tasks/ds1-translator-gaps.md), 2026-12-04): `(gflag || gflag [|| gflag]) == N` 30 sites, `(gflag && gflag) == N` 4, mixed lflag/gflag chains 8 (DS162.baf `GPL154@0x00e2`). The lflag chains themselves are 168 sites at main 4e6ae3d.

## Approach
1. Translate `(flag || flag ...) == 0/1` into an `OR(n)` trigger block (and `!=`/`== 0` into the negated form); check how `lflag` is stored first (`tools/kb.py lflag`).
2. Then `gname[N] == N` (object-name comparisons) if the same pass makes it cheap.
3. A scenario for one OR-chain site whose outcome depends on the flags.

## Done when
`todo_summary.py ds1` shows the OR-chain variants gone (record the before/after group count in the result line), the scenario passes, and `harness.py --all` passes.
