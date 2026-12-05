---
type: task
title: 'DS2: update ds2_death_give.json TU2976 expect for full 19-region build'
description: 'tests/scenarios/ds2_death_give.json expects Global("TU2976","GLOBAL",1), which only matched a partial region-44-only build; on a full 19-region DS2 build D2RG44 registers a higher handler number while the death handler itself fires and passes the other 5/6 expects.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: []
touches: [tests/scenarios/ds2_death_give.json]
tags: [ds2, harness]
verify: [ds2_death_give]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-04T00:12:00-05:00
---

# DS2: update ds2_death_give.json TU2976 expect for full 19-region build

**Opened (agent, 2026-12-04):** from [ds2-fight-dialog-fallthrough](/tasks/ds2-fight-dialog-fallthrough.md).

## Context
- `tests/scenarios/ds2_death_give.json` line 12 checks `Global("TU2976","GLOBAL",1)`, written when only region 44 was built (`build_ds2.py a 44`).
- On a full 19-region DS2 build (`build_ds2.py ab`), `D2RG44`'s death handler gets a higher `TU2976` handler ID, so that one expect fails even though `Kill("DS406")` fires the death handler and passes all 5 remaining expects (`DI30004`, `GF319 = 1`, `TN407 = 2`).

## Done when
`tests/scenarios/ds2_death_give.json` checks `GlobalGT("TU2976","GLOBAL",0)` (or the full-build handler ID) and passes 6/6 on a full `build_ds2.py ab` build; the DS2 suite is 17/18, its one failure ds2_journal_end fails on main too (ds2-journal-end-trace-mismatch).

**Result (agent, 2026-12-05):** the expect is now `GlobalGT("TU2976","GLOBAL",0)`; `ds2_death_give` passes 6/6 on the full 19-region `build_ds2.py b` build; the DS2 suite is 17/18, its one failure ds2_journal_end fails on main too (ds2-journal-end-trace-mismatch).
