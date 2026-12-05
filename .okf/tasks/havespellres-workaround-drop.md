---
type: task
title: 'Drop DSCOMBAT''s ForceMarkedSpell(1) once GemRB ships the HaveSpellRES fix'
description: 'DSCOMBAT puts ForceMarkedSpell(1) before its HaveSpellRES checks only because GemRB returned false without a marked spell (gemrb#2602). Once the GemRB the port ships has the fix, remove it and rerun the casting scenarios.'
status: draft
task_state: open
priority: 8
size: XS
depends_on: [/tasks/ship-merged-upstream-fixes.md]
touches: [gemrb/baf/DSCOMBAT.baf, .okf/gameplay/creature-spell-sets.md]
tags: [gemrb, ai, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Drop DSCOMBAT's ForceMarkedSpell(1) once GemRB ships the HaveSpellRES fix

## Goal
DSCOMBAT checks `HaveSpellRES` directly, without the `ForceMarkedSpell(1)` workaround.

## Context
- The fix: https://github.com/gemrb/gemrb/pull/2602 (issue #2601), [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md). `later` until it is merged **and** in the GemRB build the port ships (0.9.5 does not have it); then set `open`.
- `gemrb/baf/DSCOMBAT.baf` lines ~11-19 (comment and trigger); concept [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "HaveSpellRES needs a marked spell".

## Done when
The workaround and its comment are gone, the concept says HaveSpellRES works as is, and the casting scenarios pass on the shipped GemRB.

Note (2026-12-05): #2602 is merged into GemRB master (`c9226a173`); still waits for a GemRB release the port ships.

Set needs-user (2026-12-05, no more "later" tasks): waits for a GemRB release with #2602 (merged in master c9226a173), like its sibling release-wait tasks.

**Reopened (user, 2026-12-05):** no longer waits for a GemRB release. Players will run a release new enough to have the fix (the port may require it), so drop the workaround once [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md) has put the fix on `ship-install`, and validate there.
