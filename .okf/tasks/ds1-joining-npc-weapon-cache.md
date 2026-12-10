---
type: task
title: 'Joining NPCs: do they wield their weapons or the fist?'
description: 'CreatePlayer pregens joined with every quick weapon slot on the fist (ds1-pc-attacks-per-round). Check NPCs that join the party mid-game (DS1/DS2 JoinParty) and creatures with a CRE weapon; fix in GUIScript, and propose an upstream GemRB fix if the engine path is the cause.'
status: draft
task_state: proposed
parent: ds1-pc-attacks-per-round
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
tags: [combat, gemrb-engine, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Joining NPCs and the fist weapon cache

**Opened (agent, 2026-12-10)**, follow-up of [ds1-pc-attacks-per-round](/tasks/ds1-pc-attacks-per-round.md). On the ship build, a PC made by `GemRB.CreatePlayer` from a CRE with a weapon in slot word 9 fought with FIST.ITM. `Actor::CheckWeaponQuickSlot` set all four quick weapon slots to the fist on join, so `SetPersistent` skipped its weapon set-up and `weaponInfo` was never cached for the weapon (gemrb-facts "CreatePlayer and CRE weapons"). `SetupGame.WieldCREWeapons` repairs the pregens only.

**Justification**: an NPC who joins through a GPL/BCS `JoinParty` may take the same path (PCStats created on join). It would then fight with fist dice and lose its weapon proficiency and extra attacks without any error. Non-party creatures have no PCStats, but their cache on area entry was not checked either.

## Do
- Probe `GetCombatDetails(pc, 0)['Slot']` (fist 10, weapons 35-38) for a DS1 joining NPC after it joins, and for a hostile armed creature (`GetCombatDetails` takes a global ID).
- If broken: repair on join (a GUIScript hook or `WieldCREWeapons` from the join path), plus a scenario. Then propose an upstream GemRB task (CheckWeaponQuickSlot before SetPersistent's weapon set-up), within the port-scope rule.
