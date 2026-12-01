---
type: task
title: 'RANGE distance between the party and another object'
description: 'About 65 DS1 script sites test RANGE(gname[5], X) < n (or > n) where the script owner is neither side; IE''s Range() measures only from Myself, so the bodies are skipped. GemRB''s NextTriggerObject does not change the Sender, so a route needs the user''s choice.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/core.py, .okf/tasks/range-party-distance-port.md]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# RANGE distance between the party and another object

## Goal
`RANGE(a, b) < n` (and `<=`, `>`, `>=`) translates when neither side is the script's owner, so these handler bodies run instead of being skipped.

**Result (2026-12-01, needs-user):** not translatable with stock GemRB triggers; the suggested `NextTriggerObject` route does not work (see below). Nothing in the translator changed. The question for the user is below; the work that follows the answer is [range-party-distance-port](/tasks/range-party-distance-port.md), and the engine fix is [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md).

**Answer (user decision, 2026-12-01): route A, the mirror global in X's own script.** The user asked what the NextTriggerObject fix would bring (a native one-trigger translation, exact per copy, but only on a GemRB newer than 0.9.5 and only once upstream accepts it) and stayed with A. The mirror can be swapped for the native trigger if the fix reaches a release; [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) stays open for that. Build step: [range-party-distance-port](/tasks/range-party-distance-port.md).

## Question for the user
The ~65 bodies measure the party's distance to a **creature** (`D1C<oid>.CRE`; e.g. D1RG1A02 GPL 28@0x0672 `RANGE(gname[5], name(-105)) < 20` -> `REQUEST(18, gname[8], ...)`: 105 turns on the party when they come near). No GemRB 0.9.5 trigger measures between two objects when neither is the script's owner. Which route?
- **A (recommended): a mirror in X's own script.** For each (X, n) the region scripts test, the build adds to X's CRE script `IF Range(Player1, 3n) THEN SetGlobal("DSRG<oid>_<n>","GLOBAL",1)` (and 0 when not), and the region script tests that global with `InMyArea(X)` and not dead. Works on stock GemRB 0.9.5. Costs: a parallel mechanism (the working rules prefer native features; the engine cannot do it), up to one script round of lag, and copies of a multiply placed X (105 x2, 71 x4, 55 x9) share one CRE script, so the flag means "some copy is near", and copies setting it to 0 and 1 in turn need a claim scheme (for instance only set 1, with the reader clearing it).
- **B: wait for the engine fix.** [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) makes `NextTriggerObject(X)` evaluate the next trigger with X as the Sender (IESDP's meaning). The translation is then `NextTriggerObject("DS105") Range(Player1,57)`, but only on a GemRB that has the fix: on 0.9.5 the same BCS reads as `Range("DS105",57)` from the region, which is silently wrong. The port would then need a newer GemRB than 0.9.5.
- **C: leave them skipped** (as today).

## Findings
- GemRB `ParseBCS.cpp` `ReadCondition` (0.9.5 line 175, same on upstream master): `NextTriggerObject(X)` is dropped and X replaces the **object parameter** of the next trigger; the Sender stays the script's owner. So `NextTriggerObject("DS248") Range([PC],3n)` means `Range("DS248",3n)` from Myself. Our trigger.ids does not list it (code 0x40E0 is gemtrig.ids'; GemRB finds it by name in gemtrig.ids). No `TriggerOverride` either.
- `Range`, `PersonalSpaceDistance`, `NearLocation(O,-1,-1,r)` measure from the Sender. `NearLocation(O,x,y,r)` (not in our trigger.ids yet) measures O to a fixed point (r in search cells), which fits only objects that never move: none of the sites.
- Count (main's build, 2026-12-01, `grep -rh "RANGE between" work/ds1/src/baf`): 45 `RANGE(gname[5], name(-N))` (D1RG1A02 x14 on 105; 2D/223, 27/232, 27/235, 0F/71 x3 each; ...), 11 `RANGE(gname[5], gname[12])`, 5 `RANGE(gname[12], name(-N))`, 4 `RANGE(gname[7], name(-N))`, 2 others. The todo files list almost none of them: they are in the BAF comments. Placement (ETAB): 105 placed twice in 1A, 71 four times, 55 nine times, 232/8/13/35 not placed in their region (created at runtime or brought in).
- `gname[5]` in a script: `obj_ref` gives `LastTalkedToBy`, which an area/region owner never has; `Player1` (the party moves as one) is the natural choice for any route.

## Done when
A scenario shows one such body running only when the party is near the object (e.g. a D1RG1A02 site), all scenarios pass, and the RANGE TODO count drops by the translated sites (in [range-party-distance-port](/tasks/range-party-distance-port.md) once the route is chosen).
