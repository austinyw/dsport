---
type: task
title: 'Psionics: the power check (a fail pays half) and maintenance of kept-up powers'
description: 'DSPsionics.py charges a power''s full cost on every use; DS1 first rolls the power check (d20 against the power''s score) and charges half on a fail with no effect, and kept-up powers cost their maintenance each round until the points run out.'
status: draft
task_state: done
parent: psionics-psp-pool
priority: 6
size: M
depends_on: [/tasks/psionics-psp-pool.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, tools/pregens.py]
tags: [psionics, rules]
verify: [psionics_power_check, psionics_psp_pool]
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

## Work (worker, 2026-12-10)
- **Check**: roll ahead, as the WIP notes preferred. `tools/pregens.py` writes `DSPS<id>F.SPL` (`psi_fail_spl`: effect counts zeroed) next to each power and adds `ABILITY` / `MOD` to `DSPSION.2DA` from the power record's byte +0, which DS2's 3-byte records hold too (decoded: all 34 equal DS1's, asserted for 139, 144, 162, 172). `DSPsionics.py` keeps a d20 per (PC, power), readies the fail variant instead of the power while it fails, and charges `cost // 2` when the variant is cast. GemRB's innate spell failure (`IE_SPELLFAILUREINNATE`, `Scriptable::CanCast`, ship tree `Scriptable.cpp:1145`, rolled after `HandleCastingStance` depletes) would also pay and do nothing, but it is one chance per caster, not per power. Forced by the GemRB var `DSPsiCheck` (1 pass, 2 fail), which DSHarness sets from the scenario's `psi_check` (default 1): the variant is a known spell while it is ready (GUIScript memorizes only known spells; forgotten again when unwanted), and seven scenarios assert known-power counts.
- **Maintenance**: `_kept` per (PC, power) with `MAINT` > 0 after a passed cast; due each 6 s of `GemRB.GetGameTime`; effects found by `GemRB.CountEffects(pc, "", -1, -1, "", spl)` (source = the SPL); unpaid: `GemRB.RemoveEffects(pc, spl)`.
- Scenario `psionics_power_check`; `psionics_psp_pool` forces the check to pass and clears `_kept` after its casts.

## Done when
A scenario sees a failed check pay half with no effect, and a kept-up power drain its maintenance and drop when the points run out.

**Result (2026-12-10):** done. A failed check readies the fail variant DSPS<id>F; its cast paid half (20 -> 17) and left no effect; a passed Biofeedback paid 6 (-> 11), was charged its maintenance 3 a round later (-> 8), and with 2 points the next round dropped it (effects gone, pool 2): scenario psionics_power_check PASS 5/5; psionics_psp_pool PASS 6/6 (check forced to pass, maintenance cleared). An earlier run with a 40-point pool logged the drain round by round (31, 28, 25, ... 10). The rolled check (DSPsiCheck 0) has no scenario. Follow-ups: psionics-power-ranks, psionics-share-strength-drop (proposed).
