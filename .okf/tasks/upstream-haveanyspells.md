---
type: task
title: 'Upstream: HaveAnySpells() is always false'
description: 'GemRB HaveAnySpells calls Spellbook::HaveSpell("", 0), which compares every memorised spell with an empty resref, so the trigger never fires; check and file upstream.'
status: draft
task_state: ready
priority: 8
size: S
depends_on: []
touches: []
tags: [upstream, gemrb, scripting]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Upstream: HaveAnySpells() is always false

## Goal
Confirm and report (or fix upstream) GemRB's `HaveAnySpells()` trigger, which never matches.

## Context
- Found in creature-spell-weights (2026-12-03): DSCOMBAT's round roll block gated on `HaveAnySpells()` never fired for Celgor, who has 15 memorised spells. GemRB `Triggers.cpp` `HaveAnySpells` returns `actor->spellbook.HaveSpell("", 0)`, and `Spellbook::HaveSpell(const ResRef&, flags)` `continue`s on every memorised spell whose resref differs from the given one, so an empty resref never matches. DSCOMBAT uses `ForceMarkedSpell(1)` + `OR(n) HaveSpellRES(...)` instead (`tools/dscombat.py`).
- Original IE: true if the creature has any memorised spell left (BG2 trigger 0x4032).
- Related: [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md) (HaveSpellRES needs a marked spell). Upstream workflow: [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md).

## Done when
A one-line fix (treat an empty resref as "any") with a GemRB test or a minimal reproduction, ready for an upstream issue + PR (split into a needs-user `-submit` task as usual).
