---
type: task
title: 'Psionics: the power check (a fail pays half) and maintenance of kept-up powers'
description: 'DSPsionics.py charges a power''s full cost on every use; DS1 first rolls the power check (d20 against the power''s score) and charges half on a fail with no effect, and kept-up powers cost their maintenance each round until the points run out.'
status: draft
task_state: in-progress
parent: psionics-psp-pool
priority: 6
size: M
depends_on: [/tasks/psionics-psp-pool.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, tools/pregens.py]
tags: [psionics, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T06:00:00Z
---

# Psionics: the power check and maintenance

**Opened (agent, 2026-12-07):** follow-up of [psionics-psp-pool](/tasks/psionics-psp-pool.md), which built the pool (cost, refusal, rest refill) but left these two DS1 rules out.

## Why
[DS1 psionics](/gameplay/psionics.md) "Using a power": step 2-3, the power check (score = ability + modifier + rank − 1 from the power record's byte +0; d20 ≤ score, 20 fails, 1 succeeds) decides whether the effect happens, and a fail still pays half the cost; step 5, a power with a maintenance cost (`DSPSION.2DA` `MAINT`, −1 = none, 0 = free) stays up and costs its maintenance every round, and drops (its effects end) when the points run out. Today the SPL always takes effect and kept-up powers last an hour (`tools/spells.py` comment on `PSIONICS`).

## Do
- Decide how a failed check can stop the SPL's effects in GemRB 0.9.5 (a check before the cast, or an effect-level condition), and charge half on a fail.
- Charge maintenance per round for a kept-up power and remove its effects when the pool cannot pay; check with a scenario.

## WIP notes (worker, 2026-12-10, parked: the session's budget was too small for build + scenario + DS1/DS2 gate; nothing built or changed yet)
- DSPsionics.py sees a cast only after it happens (a ready copy turned depleted), so the SPL's effects are already applied by then. Two ways to stop them on a fail:
  - **After the fact**: GemRB 0.9.5 has `GemRB.RemoveEffects(globalID, SpellResRef)` (ship tree `GUIScript.cpp:8589`) and opcode `RemoveEffectsByResource` (321, `FXOpcodes.cpp:727`). Fine for self-target powers; for a power cast on someone else the timer does not know the target, and removing by resref on every area actor would also undo earlier good casts.
  - **Roll ahead (preferred, not tried)**: roll the next check per power in the timer; when it will fail, the ready copy is a "fail" variant (e.g. `DSPSnnnF`, same name/icon, no effects, written by `tools/pregens.py`), charged half when depleted. Same odds as rolling at cast time and works for targeted powers. Check the action bar/spellbook shows the variant as the same power.
- Maintenance: give kept-up powers a long duration, charge `MAINT` per round in the timer while the caster still has the power's effects, and `GemRB.RemoveEffects` them when the pool cannot pay (self-target powers; a targeted kept-up power needs its target, the same open point as above).

## Done when
A scenario sees a failed check pay half with no effect, and a kept-up power drain its maintenance and drop when the points run out.
