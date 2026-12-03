---
type: task
title: 'Upstream: HaveSpellRES is false while no spell is marked'
description: 'GemRB GameScript::HaveSpell returns false for a resref argument when LastMarkedSpell is 0, before it checks the resref; prepare an upstream fix on a pr- branch.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/creature-spell-ai.md]
touches: [gemrb-wt/pr-havespellres-marked]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:00:00Z
---

# Upstream: HaveSpellRES is false while no spell is marked

## Goal
An upstream GemRB fix so `HaveSpellRES("X")` works without a marked spell; our DSCOMBAT works around it with `ForceMarkedSpell(1)`.

## Context
- `gemrb/core/GameScript/Triggers.cpp` `GameScript::HaveSpell` (shipped 0.9.5, line ~1296): `if (parameters->int0Parameter == 0 && Sender->objects.LastMarkedSpell == 0) return false;` runs before `if (!parameters->resref0Parameter.IsEmpty()) return actor->spellbook.HaveSpell(resref, 0);`. HaveSpellRES (same trigger id, string argument) has int0 0, so it is false for every creature that never marked a spell. The fix: check the resref first (or skip the marked-spell test when a resref is given). Check upstream master first; it may be fixed.
- Workflow: [Upstream PR task workflow] in memory / `.okf/reference/gemrb-upstream-mrs.md`: worktree `D:\Downloads\gemrb\gemrb-wt\pr-havespellres-marked` from `upstream/master`, commit ready to push to the user's fork, then `needs-user`. Never touch the shipped binary or `gemrb-wt\ship`.
- Found by [creature-spell-ai](/tasks/creature-spell-ai.md); concept: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI".

## Done when
A signed commit with the fix (and a short PR text) sits on `pr-havespellres-marked`, task set to needs-user for the push.
