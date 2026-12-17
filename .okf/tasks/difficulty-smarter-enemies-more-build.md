---
type: task
title: 'Difficulty: more smarter-enemy tactics, build'
description: 'Build the further Hard/Hideous DSCOMBAT tactics the user picks from difficulty-smarter-enemies-more (menu 7-15), DS1 and DS2, with scenarios that show each at its level and nothing changed at Balanced.'
status: draft
task_state: open
parent: difficulty-smarter-enemies-more
priority: 4
size: L
depends_on: [/tasks/difficulty-smarter-enemies-more.md]
touches: [tools/dscombat.py, tests/scenarios/]
tags: [difficulty, ai, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T21:00:00Z
---

# Difficulty: more smarter-enemy tactics, build

## Why
The user wants Hard and Hideous to get harder through enemy behaviour, not more HP (2026-12-11).
[difficulty-smarter-enemies-more](/tasks/difficulty-smarter-enemies-more.md) lists tactics 7-15 with their GemRB
route and proposed level; this is the work once the user has picked.

## Picked (user, 2026-12-12)
Tactics 7-14 at the menu's levels (7, 8, 11, 13 Hard and Hideous; 9, 10, 12, 14 Hideous only), DS1 and DS2. Not 15
(morale): the originals have no such rule. Tactic 9 fires only for monsters that carry a healing item; giving some
enemies fruit at Hideous is [difficulty-hideous-enemy-fruit](/tasks/difficulty-hideous-enemy-fruit.md), so its
scenario gives the monster the item itself.

## Known before starting (2026-12-12, from [gemrb-live-mcp](/tasks/gemrb-live-mcp.md))
Tactic 11 (archers keep range): in DS1 on the 0.9.5 ship build, a bow made by `CreateItem` (DI01017) lands in a
backpack slot (18), and `EquipItem("DI01017")` does not move it into a weapon slot, so `IsWeaponRanged(Myself)` stays
0. The pregen fighter Torvak wields `FIST`. The tactic's scenario must place the bow in a weapon slot itself (find the
right slot action first; `FillSlot(SLOT_WEAPON)` resolves to slot -1 in DS1 and GemRB exits with
`[Inventory/FATAL]: Invalid slot: -1!`). The `gemrb-live` MCP server answers such checks in a second.

## Do
- Read the parent's "Proposed menu" and the user's answers; build only the picked tactics, at the picked levels, as
  `Difficulty`-gated blocks in `tools/dscombat.py` for DS1 and DS2 (as [difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md)
  did: no always-matching Continue head block, each pick its own block).
- Before using a trigger, action or object (`SpellCast`, `Shout`/`Heard`, `StateCheck`, `ProtectObject`, `UseItem`,
  ...), check its 0.9.5 behaviour in the ship tree and record it in `gemrb-facts.md`.
- Extend `--selftest` (every new block gated) and the tactic scenarios with a counter per tactic; Balanced counters 0.
- Keep `bout_pacing`, `creature_spell_pick`, `creature_spell_area_aim`, `ds2_ai_heal_ally`, `difficulty_tactics`,
  `ds2_difficulty_tactics` passing.

## Done when
Each picked tactic shows in a scenario at its level in both games and not at Balanced; the suite gate passes.
