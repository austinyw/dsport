---
type: task
title: 'bafbuild: check side-IF Continue() blocks for instant writes that tested triggers read'
description: 'Side-IF blocks (InitBuilder.side_body) are Continue() blocks too; SIDE_STOP keeps SET out, but REQUEST-made actions such as SetGlobal("AL<n>") or ChangeEnemyAlly are instant and could flip later blocks the same way prefixes did.'
status: draft
task_state: done
verify_none: measurement only; no tool, game file or scenario changes (the counter was temporary and reverted)
parent: baseline-regression-2026-12-11-1
priority: 3
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translator, bafbuild]
---

# Side-IF blocks and instant writes

## Context
baseline-regression-2026-12-11-1 found that GemRB runs a `Continue()` block's instant actions (`gemrb/override/instant.ids`:
SetGlobal, ChangeEnemyAlly, ...) before it tests the blocks below. Shared prefixes and side calls now go inline when
`bafbuild.instant_hits` sees such a write to a tested variable. Side-IF blocks (`side_next`/`side_body`, task
ds2-bafbuild-sequential-if-unroll) are not checked: `SIDE_STOP` keeps `SET`/`ACCUM`/INCDEC out of their bodies,
but REQUEST actions translate to instant writes too (`SetGlobal("AL55",...)`, `SetGlobal("MD<n>")`, `ChangeEnemyAlly`).

## Justification
If a later block tests one of these (e.g. `Global("AL55",...)` or `Allegiance("DS55",...)`), the side block silently
changes which blocks match, the same failure mode as set_door. No scenario fails today, so it is proposed only.

## Approach
1. Run `instant_hits(conds, side_body actions)` over each unit's side blocks in a dry-run build; count hits per game.
2. If any, walk those IFs inline (as for side calls) and check DS1/DS2 BAF size and the suite.

## Done when
- Either no side block hits (recorded here), or hits are walked inline and the suite passes.

## Result (2026-12-12)
No side block hits, in either game. Done with a temporary counter in `InitBuilder` (reverted, not committed): each block made by
`side_body` (`run`, the `self.finish(('and', [path, f]), body, cont=True)` call) was tagged, and after `resolve_prefixes`
it was checked with `instant_hits(conditions of every other path of the unit, its actions)`. Fresh Stage A on fork 8e6c34a6:
- DS1 (`build_game.py a`): 561 side blocks, 0 hits.
- DS2 (`build_ds2.py a`): 820 side blocks, 0 hits.
So no side IF needs to go inline today. `blocks_baf`'s `queue_holds` still puts a `NoAction()` hold in front of a
Continue() block whose instant SetGlobal a later block reads, but it does not cover `ChangeEnemyAlly`/`ChangeSpecifics`.
None of these side blocks hit through allegiance either, so nothing needs that today.
