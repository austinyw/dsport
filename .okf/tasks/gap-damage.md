---
type: task
title: 'DS1 translation gap: DAMAGE and PHYS_DAMAGE (37 sites)'
description: 'PHYS_DAMAGE(obj, 1000) kills (15 of 21); DAMAGE(gname[5], lnum) hurts the active PC by a computed amount (16).'
status: draft
task_state: done
verify: [phys_damage_kill]
priority: 4
size: S
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/phys_damage_kill.json, .okf/engine/gemrb-facts.md]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: DAMAGE / PHYS_DAMAGE

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `no mapping for PHYS_DAMAGE` 21: `PHYS_DAMAGE(name(-233), 1000)` 15 (G0690001 `72@0x1dcd`), `gname[7]` 3, `(32766, 25)` 3 (rgn27 info point 2013 `GPL47@0x034e`).
- `no mapping for DAMAGE` 16: `DAMAGE(gname[5], lnum[0])` 11 (S193DE8A `193@0x0474`), `RAND`/constant 3.
- GemRB: `Kill(O)` and damage actions/effects; check with `tools/kb.py ApplyDamage`.

## Approach
1. PHYS_DAMAGE with 1000 -> `Kill`; other constants -> a damage action.
2. DAMAGE with a mirrored variable or RAND: a constant per branch, or a spell with a dice range for RAND.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (2026-12-06)
Mapped `DAMAGE` and `PHYS_DAMAGE` in `tools/translate/actions.py` (`>= 1000` -> `Kill(who)`, `0 < amt < 1000` -> `ApplyDamage(who, amt, 0)`, `who == 32766` -> `Player1..6`, `RAND(n)` / `RAND(n)+k` -> expected value) and documented `ApplyDamage` in `.okf/engine/gemrb-facts.md`. `todo_summary.py`: DS1 **1788 -> 1762** (-26; `PHYS_DAMAGE` 21 -> 0, `DAMAGE` 16 -> 11 computed amount), DS2 **4674 -> 4657** (-17; `PHYS_DAMAGE` 4 -> 0, `DAMAGE` 17 -> 4). Proved `tests/scenarios/phys_damage_kill.json` (main FAIL 0/3, head PASS 3/3); DS1 `harness.py --all` 146/146, DS2 `harness.py --all --ds2 -j 2` 24/24.
