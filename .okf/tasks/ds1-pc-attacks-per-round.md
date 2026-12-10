---
type: task
title: 'DS1 PC attacks per round: Gerakis''s 1.5x (gladiator 3/2)'
description: 'DS1 shows Gerakis (gladiator 3) at 1.5 attacks; his record stores attack halves 3 (K''Ratchek 3, Cermak 2, Cilla 2). GemRB gives every PC 1 attack from its weapon-style table, overriding the CRE byte.'
status: draft
task_state: done
verify: [ds1_default_party]
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: []
touches: [tools/rules.py, tools/pregens.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 PC attacks per round

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Captures 009/013: Gerakis "DAM: 1.5x1D6+12"; Cermak and Cilla 1x. SEGOBJEX records 32000-32003 store attacks_halves 3 3 2 2. Tried (2026-12-06): writing the CRE attacks byte 0x53 (7 = 3/2) for party 6. It was in the CRE, but GemRB read IE_NUMBEROFATTACKS 2 for all four: `Actor.cpp` (around line 3080) resets a PC's base APR to 2 + the weapon-style bonus (`GetStyleExtraAPR`, wspatck.2da by proficiency) once a weapon is equipped.

## Do
- Find DSUN.EXE's PC attack rule (gladiator 3/2 from level 1? fighters by level?) and express it the GemRB way: wspatck.2da rows, or a permanent APR effect in CLABGLAD (`rules.GLAD_ABILITIES`) like DSGLADAC.
- Assert IE_NUMBEROFATTACKS 3 for Gerakis in `ds1_default_party`.

## Done when
Gerakis fights with 3 attacks per 2 rounds, as DS1 shows.

## Result (2026-12-10)
- **Cause**: GemRB did not fail to read 3/2; no pregen wielded its weapon at all. After `CreatePlayer`, all four quick weapon slots pointed at the fist (`Actor::CheckWeaponQuickSlot` on join saw the unset 0xffff slots as empty, so `SetPersistent` skipped its weapon set-up). The area entry's `EquipItem` then returned early without caching. Probe, before: `GetCombatDetails(pc, 0)` Slot 10 (fist), Proficiency 0, 1d4, APR 2 for all four, while `GetEquippedQuickSlot(pc)` said 10 (weapon 1) and the scenario's "wielded" check passed. `SetEquippedQuickSlot` and `EquipMostDamagingMelee()` did not repair it. Details: gemrb-facts "CreatePlayer and CRE weapons".
- **Fix**: `SetupGame.WieldCREWeapons` (after each pregen's `CreatePlayer`) calls `SetupQuickItemSlot(pc, ACT_WEAPON1 + i, 10 + i, 0)` per filled weapon slot, then `SetEquippedQuickSlot(pc, first, 0)`. After: Slot 35 with proficiency stats 101 106 102 90 and dice d6 d6 d6 d8, all as the items' ITM bytes.
- **Attacks**: with the weapon wielded, the port's `wspatck.2da` (2 stars = specialist, +1/2 below level 7) gives Gerakis (club, 2 stars) 3 halves, as DS1's 1.5x and record +0x2A. Cermak's port-picked 2 quarterstaff stars gave him 3, but DS1 shows 1x, so his 4 stars are spread at 1 (quarterstaff, sling, blunt, dagger). Now APR is 3 3 2 2 = records 32000-32003. K'Ratchek's 3 is her record's +0x2A; her capture's 4x1D6+7 is the natural-attack question of ds1-thrikreen-pc-natural-attacks.
- **DSUN.EXE rule**: not traced in the exe. The DS1 records show no simple class/level rule: human gladiators level 2-5 have 2 halves (10 records), half-giant gladiators level 3 have 3 (5), warriors from level 7 have 3. The port keeps its BG2-model rule (specialists 3/2 early), which matches all four starting PCs.
- Scenario `ds1_default_party` (PASS 14/14) now checks the cached weapon (internal slot 35, proficiency, die) and IE_NUMBEROFATTACKS [3, 3, 2, 2].
- Follow-up (proposed): ds1-joining-npc-weapon-cache (NPCs joining mid-game may hit the same fist cache; upstream fix if so).
