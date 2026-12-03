---
type: task
title: 'Upstream: HaveSpellRES is false while no spell is marked'
description: 'GemRB GameScript::HaveSpell returns false for a resref argument when LastMarkedSpell is 0, before it checks the resref; prepare an upstream fix on a pr- branch.'
status: draft
task_state: done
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
A signed commit with the fix (and a short PR text) sits on `pr-havespellres-marked`; the push is [upstream-havespellres-marked-submit](/tasks/upstream-havespellres-marked-submit.md) (two-task shape: this task ends `done`).

## Result (2026-12-03)
- Still on upstream/master cd2140f1a: the check came in with c1f780ffb ("more LastMarkedSpell use #423", 2020) above the resref branch. Only IWD2's MarkSpellAndObject / SetMarkedSpell / ForceMarkedSpell set LastMarkedSpell, so HaveSpellRES was never true in other games.
- `pr-havespellres-marked` = one signed commit `798691ec0` on cd2140f1a: the resref branch moved above the marked-spell check (4+/3-). clang-format 17 and `upstream_check.py lint` clean.
- Test: `tools/gemrb_havespellres_test.py <install> <name>` (demo game; Player1 gets an innate copy of the port's DSSP019.SPL via AddSpecialAbility and an override script via ChangeAIScript; output `build/hsrtest/<name>/run.log`). Patched: HaveSpellRES 24x, DayNight 12x, control `HaveSpellRES("HSRNONE")` never. Unpatched master (`pr-upstream-fullscreen-cursor-install`): 24x, nothing fires. Pitfalls: a wizard SPL is not memorised on the demo PC (no slots), hence the innate copy; the control block must come first, or the true block ends the round before it is evaluated.
- Unit tests: 280 passed, the 2 known VFS failures, 0 new.
- `/code-review medium` on the branch: no findings in the change. Pre-existing: HaveAnySpells always false (already [upstream-haveanyspells](/tasks/upstream-haveanyspells.md)); `hasinnateability` mapped to HaveSpell, its own function dead (filed [upstream-hasinnateability-unused](/tasks/upstream-hasinnateability-unused.md)).
- Texts: `D:\Downloads\gemrb\pr-text\issue-havespellres-marked.md`, `pr-havespellres-marked.md`.
