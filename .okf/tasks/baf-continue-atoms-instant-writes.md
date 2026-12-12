---
type: task
title: 'Audit the other Continue() blocks (instances.py atoms, arm sets) for instant writes that later blocks test'
description: 'A scan of the built BAF finds unheld Continue() blocks whose instant SetGlobal/ChangeEnemyAlly writes a variable a later block tests: DS1 1252 of 2804, DS2 2334 of 8029. Side IF, prefix and side-call blocks are checked; these others are not.'
status: draft
task_state: done
parent: bafbuild-side-if-instant-writes
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/instances.py]
tags: [translator, bafbuild]
verify_none: audit only; no build input, tool or scenario changed (findings recorded in translator-internals, the defect found is task instances-atoms-queued-guard-writes)
---

# Other Continue() blocks and instant writes

## Context
bafbuild-side-if-instant-writes found no side-IF block that hits (`instant_hits`). A cruder scan over the whole BAF output
(main's Stage A, fork 8e6c34a6) looks at every `Continue()` block that does not start with the `NoAction()` hold
(`queue_holds`). It counts the blocks with an instant write (`SetGlobal*`, `ChangeEnemyAlly`, `ChangeSpecifics`) to a
variable or object that any later block of the same script tests. DS1 had 1252 of 2804 such blocks, DS2 2334 of 8029.
Most come from other sources: the `instances.py` "shared instant/expanded action atoms" blocks
(D1RG0B: `IF BitCheck("IXD1RG0B_0","MYAREA",1) THEN SetGlobal("DS_AREA","GLOBAL",1011) Continue()`, and the init guard
tests DS_AREA), ArmSets arm blocks, and shared reset entry blocks. Many may be fine by design (an atom that runs for the
block that set its bit, then the next tick). The scan does not model that, and it does not model a queue already
non-empty. `queue_holds` covers only SetGlobal*, not ChangeEnemyAlly or ChangeSpecifics.

## Justification
This is the failure mode of set_door / count_creatures_cap (pitfalls: a `Continue()` block's instant write flips which
blocks below match), at a scale the side-IF check could not rule out. It is proposed, not open: no suite scenario fails.

## Approach
1. Sort the hits by source (instances atoms, arm sets, reset entry, other) and argue or test why each kind is safe. For
   example, the atom's IX bit is set by the path block of the previous tick, so the guard has already moved on.
2. For any unsafe kind, add the hold (`queue_holds`, extended to ChangeEnemyAlly/ChangeSpecifics) or keep the actions inline,
   and prove it with a harness scenario.
The scan (run from the worktree root, `python scan.py ds1 ds2`):
```python
import glob, re, sys; sys.path.insert(0, 'tools/translate'); sys.path.insert(0, 'tools')
from bafbuild import instant_hits, HOLD, CONTINUE
for game in sys.argv[1:]:
    n = hits = 0
    for p in glob.glob(f'work/{game}/src/baf/*.baf'):
        bl = [(m[1], [a.strip() for a in m[2].splitlines() if a.strip() and not a.strip().startswith('//')])
              for m in re.finditer(r'^IF\r?\n(.*?)^THEN\r?\n\s*RESPONSE #\d+\r?\n(.*?)^END', open(p).read(), re.M | re.S)]
        for i, (c, acts) in enumerate(bl):
            if acts and acts[-1] == CONTINUE:
                n += 1
                hits += acts[0] != HOLD and instant_hits([x for x, _ in bl[i + 1:]], acts)
    print(game, n, hits)
```

## Done when
- Each kind is recorded as safe, with a reason, or fixed with a scenario; the suite passes.

## Result (2026-12-12)
Result: every kind is safe for instant writes; recorded in translator-internals ("Audit of the other Continue()
blocks"). Main's Stage A at f9c8a327: DS1 1064 hit blocks (1001 other, 54 atoms, 9 arms), DS2 573 (467, 102, 4).
Atoms and arms run first in the pass after their source block, which has no `Continue()`, so their instant writes
show the values the inline actions would have given. Reset entries: only resume units (`P..` > 0) read the
locals. DSPI*: an intended cascade. Other: after dropping pairs exclusive on a literal the block does not write,
and those an `ActionListEmpty()` shuts, DS1 41 and DS2 119 pairs remain. None shares a trigger or resume variable
(same handler or unit), so all are cross-entry-point interleavings. The 11 TU2975/DSFIGHT pairs that do share
one are exclusive by `CombatCounterGT(0)` vs `CombatCounter(0)`.
Found the opposite defect: an atom queued behind a non-instant action lands its writes a pass late. 37 DS1 and
135 DS2 source blocks can then fire twice (D1RG1A01 resume reset, D2RG4308 trigger clear, DS122). Filed as
instances-atoms-queued-guard-writes (proposed, with the check), plus a pitfalls entry. The gemrb-live session
could not show it: the D1RG1A01 region script did not tick, and D2RG43 opens an arrival dialog.
