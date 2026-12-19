---
type: task
title: 'DS2 Exists("DS<oid>"[rect]) on a scenery object is always false'
description: 'Box tests on an object that is only an info point (no actor, e.g. 1002 in D2RG33: 83 Exists("DS1002"[2928.0.6144.4704]) lines) can never match, since no actor carries its name. Fold them with bafbuild.scenery_ids and the placement position, as the presence guard now is.'
status: draft
task_state: done
parent: ds2-info-point-object-guard
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/actions.py]
tags: [ds2, translator]
verify_none: 'the folded D2RG33 blocks sit at resume point 9, which no path enters (follow-up ds2-rg33-resume-9-unreachable); proof is the built BAF (no "DS1002"[rect] left)'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 Exists("DS<oid>"[rect]) on a scenery object

**Opened (agent, 2026-12-10):** from [ds2-info-point-object-guard](/tasks/ds2-info-point-object-guard.md). That task made "is object N in this region" a constant for fixed scenery objects (`bafbuild.scenery_ids`, `core.scenery_of`). A different test on the same kind of object still reads an actor by name: D2RG33.baf has 83 `Exists("DS1002"[2928.0.6144.4704])` lines (70 positive, 13 negated), and object 1002 is placed only as an info point (`Obj1002_*` in D2RG33.yaml, no actor). `Exists` finds no actor called DS1002, so those paths never run.

**Justification:** the same always-false bug as the parent, in another trigger form; it blocks whatever D2RG33's script does when 1002 is inside that box.

## Leads
- Find the formula that writes `Exists("DS<oid>"[rect])` (grep core.py / actions.py for `Exists(`), and when `core.scenery_of` holds, compare the object's placement (ETAB position, as `object_points`) with the rect statically.
- Check the other object ids that appear in such tests (DS66, DS139, DS445, DS2505, DS277, ...): most are actors or sensor hosts and are fine.

## Done when
D2RG33's 1002 box tests fold to constants for its placement, and a scenario shows the branch that needs 1002 in the box running.

## Work done (agent, 2026-12-18)
- **Fold** (`core.scenery_cell_formula`, called from `core._pos_cmp`; `bafbuild.placed_cells` as `env['_placed']`): a GETXY cell test of a scenery object compares its ETAB placements (DS cells x//16, y//16) with the box: all in -> true, none -> false. Mixed (several placements): the copy GETXY reads is the one a RANGE(X, name(-oid)) found nearest to X (`env['_reg8_near']`, kept by SET_OTHER and GETXY as `getxy_near`), so when the copies differ along one axis only the test becomes "X (the party: Player1) in the stretch between the midpoints", an `Exists(Player1[rect])`.
- **D2RG33** (1002 at cells x 5 and 69; D2RG33 is drawn twice side by side, MAS 51 asks which half the party is in): the 22 `Exists("DS1002"[2928.0.6144.4704])` lines in this build (the 83 of the task text came from an older build) are now `Exists(Player1[1824.0.6144.4704])` (cell 38 = midpoint). The worktree build has no `"DS1002"[` left.
- **Also folded**: `RANGE(copy of X, name(-X))` for a scenery X is always found (`core.range_formula`; the TODO MAS51@0x0110 is gone), and "both here" with one side scenery is "the other side here" (`core.presence_formula`). D2RG3A38 (5106, both placements at cell x 63, box x >= 64) folds to false: same behaviour as before, the always-false test is gone.
- **Left**: MAS51@0x0120 / 0x014e: RANGE(1002, 2232) where 2232 is scenery too, then TELEPORT of info point 2232 by +63 cells into the party's half. The port already has both copies of 2232 placed, so nothing is lost; left as TODO.

## Open question (needs-user)
"Done when" asks for a scenario showing the 1002 branch running. I could not make one:
- All 22 folded blocks sit at resume point 9 of PD2RG33, which is entered only from resume points 2 and 13, and nothing sets PD2RG33 to 2 or 13 (`grep 'SetGlobal("PD2RG33","GLOBAL",\(2\|13\))'` over every built BAF: none). So the branch is unreachable in play, before and after this change. Filed as [ds2-rg33-resume-9-unreachable](/tasks/ds2-rg33-resume-9-unreachable.md).
- Forcing `SetGlobal("PD2RG33","GLOBAL",9)` after the init (GF005 = 1, GF126 = GF333 = 0, GN085 = 24576) with the party in the right half ([3176, 2502]) or the left one ([360, 2952]) gave the same result for every probe (DS166/167/169/171/200/201/204/205/168/172/164/2200 present, DS171 still neutral, IXD2RG33_0 != 4), so no player-visible difference could be shown. Note: `Exists(Player1[rect])` in a scenario `expect` is useless (the text parser drops the rectangle; it passed at x = 360).
- Decide: accept the static proof (built BAF diff above) and close this with `verify_none`, moving the scenario to the follow-up once resume point 9 is reachable; or keep it open until then.

## User answer (2026-12-18)
Accepted the static proof (user): closed with `verify_none` (built BAF: no `"DS1002"[rect]` left, 22 lines folded to `Exists(Player1[1824.0.6144.4704])`). The scenario showing the right-half branch moves to [ds2-rg33-resume-9-unreachable](/tasks/ds2-rg33-resume-9-unreachable.md), whose Done when already asks for it.
