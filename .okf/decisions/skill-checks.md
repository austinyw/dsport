---
type: decision
title: "Skill, ability, class and lock checks"
description: "How DS1 thief skill checks (REQUEST 3), STAT_ROLL, class-bit/ability field tests and LOCKED doors map onto GemRB's BG2-style engine."
status: draft
tags: [decisions, rules, skills, translator, doors]
generated:
  by: antigravity/gemini
  at: 2026-11-29T05:23:00Z
---

# Skill, ability, class and lock checks

Task: [Skill checks](/tasks/skill-checks.md). Fits [Rules closer to BG1/BG2](/ideas/bg2-like-rules.md) and [Native engine features first](/project/working-rules.md).

## Engine constraints (verified in GemRB 0.9.5 source)
- **`CheckSkill`/`CheckSkillGT` do not work in `darksun`**: `Actor::GetSkill` reads IWD2's `skillsta.2da` (`skillstats`), which BG2-style games lack (always returns -1 / false). Thief skills and ability scores are standard stats checked with `CheckStat`/`CheckStatGT`/`CheckStatLT` (`trigger.ids` 0x4044–0x4046): `25` Lore, `26` Open Locks, `27` Move Silently, `28` Find/Remove Traps, `29` Pick Pockets, `135` Hide in Shadows, `36` STR, `38` INT, `39` WIS, `40` DEX, `41` CON, `42` CHA.
- **`Actor::GetSkillBonus` applies to non-thieves**: `Actor::RefreshPCStats` (`Actor.cpp:3080`) adds `skilldex` and `skillrac` bonuses to every actor's modified thief-skill stats, even with 0 thief levels (a DEX-20 halfling non-thief gets +30 Open Locks). Therefore every thief-skill check pairs `CheckStatGT` with `LevelInClassGT(PlayerK, 0, 4)` (THIEF = 4; works for single-, multi-, and dual-class thieves), matching DS1's `ThiefSkills.Eligible`.
- **Native ARE door locks**: `Highlightable::TryPickLock` checks `actor->GetStat(IE_LOCKPICKING) >= LockDifficulty` (100 = unpickable). `Door::TryPickLock` unlocks the door and grants lockpick XP.

## Mapping

| DS1 mechanism | Sites in DS1 | GemRB mapping | Notes / no-dead-end guarantee |
|---|---|---|---|
| `REQUEST(3, who, skill, situation)` | 13 sites in DS1 (10 GPL chunks), more in DS2; situations −40 to +10 | Party best (`Player1..4`): `LevelInClassGT(PlayerK, 0, 4)` + `CheckStatGT(PlayerK, dc - 1, stat)` with `dc = 51 - situation` (`SKILL_PASS`); `situation >= 51` is always true | **Source**: yuan-ti `dsun-exe-reference` §"Thief skills" (`87B3:030B` chance, `04F5` situation, `0488` roll): success when `rand() % 100 < chance + situation`; chance is 0 without thief levels, for all eight skills. The port passes when that roll succeeds more than half the time (`skill + situation >= 51`), as STAT_ROLL below. Skills 0–4 map 1:1 (PP/OL/FT/MS/HS); Hear Noise (5) → `IE_TRAPS` (28, detection); Climb Walls (6) → `IE_STEALTH` (27, agility); Read Languages (7) → `IE_LORE` (25; no site uses it). DCs: 43–51 in Slave Pens (`gpl137`/`138`/`146`), 48 at the Lava Dome trap (`gpl164`), 53–55 in Teaquetzl (`gpl069`/`071`), 61 at the mountain secret (`gpl038`). Every site has a non-thief fallback (keys/bashing, INT roll, rope, optional shortcut/bonus). |
| `BITSNOOP(obj.71.17, mask)` / `(obj.71.17 & mask) > 0` | 10 sites | `OR` of `LevelInClassGT(Player1..4, 0, cid)` over matching classes (`0x00F` Cleric 3, `0x010` Druid 11, `0x020`/`0x040` Fighter 2, `0x080` Preserver 1, `0x100` Psionicist 22, `0x200` Ranger 12, `0x400` Thief 4) | Field 17 holds one bit per class the character has (ref/opends `gplx-field-map` §"Class bits"). BITSNOOP is `(a & b) == b` (ref/opends `gpl-opcodes`, DS1 handler at file `0xa5a3`); every class-bit BITSNOOP site has a one-bit mask (1024), so it equals the overlap test. `& 417 > 0` (`gpl056`) is a true overlap. Gates thief-only options (Trustee pickpocket `G146000C`, Slave Pens door lock-picking `G138xxxx`, sewer grate `G137029B`, Teaquetzl safe/secret door `gpl069`/`071`) plus Preserver/Psionicist/arcane checks. |
| `obj.71.17 == mask` | 2 sites (DS1 `gpl142@0x14b0` `== 128`, `@0x14c3` `== 256`) | `OR` of `Class(Player1..4, cid)` (`party_single_class_formula`): a member who is exactly that single class | A multi-class character has several bits, so `== 128` means single-class preserver: a fighter/preserver fails it. Only masks that name one GemRB class translate (fighter and gladiator share class 2). Caveat: GemRB's `Class()` reads the new class of a dual-class character whose old class is still inactive, where DS's bits hold both. |
| `STAT_ROLL(who, difficulty, ability)` | 3 sites (`gpl031`, `135`, `151`) | Party best `CheckStatGT(Player1..4, dc - 1, stat)` with `dc = 11 - mod` (`mod = +5, 0, -5, -10` → DC 6, 11, 16, 21) | **Source**: yuan-ti `dsun-exe-reference` (`7372:067D`, table `3971:0004`): d20 = `rand × 20 / 32768`, 19 fails, else success under ability + mod; 32766 tries each member until one succeeds. The port's DC is the exact >50% threshold. No dead ends (persuasion/bluff/intimidation branches). |
| `obj.23..28 op c` and `(RAND(m)+b) op (obj.23..28+c)` | ~30 sites | Direct `CheckStatGT` / exact complement `!CheckStatGT` over `Player1..4`; rolled checks evaluated at the roll's median `b + (m - 1) // 2` (`RAND(m)` is 0..m-1) | Covers STR/DEX/CON/INT/WIS/CHA checks across dialogs and scripts (e.g. Chaya CHA > 14, Teaquetzl INT fallback, Keldar STR/INT). |
| DS `LOCKED` doors (`flags = 0x03`, not `STUCK\|SECRET`) | 19 door pairs (`D1RG26`, `D1RG27`, `D1RG29`) | Native `DOOR_LOCKED` with `LockDifficulty = 25` (`doors.LOCK_DIFF`); `DoorRef.stuck` covers `0x0E` so `SET_DOOR` still emits `Unlock` + `OpenDoor` | `STUCK\|SECRET` (`0x0C`) doors stay `LockDifficulty = 100` (unpickable; opened by key/lever/dialog). Caveat: the demo HUD has no Pick Lock / Bash action-bar button yet (Phase 4 UI) and `strmod.2da` is still the demo stub (`BEND_BARS_LIFT_GATES = 0`). |

## Why party-best (`Player1..4`) and deterministic thresholds
- **Deviation from DSUN.EXE**: a party skill check (`REQUEST(3, 32766, …)`, `87B3:028D`) is meant to roll for the member with the best chance, but its search starts from slot 0 and keeps a lower one, so it always rolls for the first slot (yuan-ti `CharacterRules.PartySkillCheckBest`). The port takes the best thief, as the code means to and as `tools/traps.py` does for REQUEST 7.
- **Party-best**: All five pregen parties place their thief in different slots (`Player1`–`Player4`), and in DS1 the party moves as one unit (matching `tools/traps.py` for `REQUEST 7`). Checking `Player1..4` lets the party's thief or face step up without manual single-character selection, and avoids ambiguity in DS1 USE dialogs (`G138xxxx`, `G137029B`) where `gname[6]` is the PC rather than the door actor `Myself`.
- **Deterministic thresholds**: Match GemRB's native `TryPickLock` (`skill >= DC`), make skill-point investment predictable rather than save-scummed, and avoid IE `RandomNum` re-roll hazards and 20x bucket bloat in dialogs.

## Scenario coverage
- `skill_dialog_pickpocket` and `skill_dialog_trap` raise non-thief Torvak (Player1, party 1) above the DC while Navo (the thief) stays below it, and expect failure: they fail if the `LevelInClassGT` pairing in `skill_check_formula` is dropped (checked by mutation, 2026-12-01).
- `skill_dialog_pickpocket` then removes Navo with `GemRB.LeaveParty(3)` and expects no pick-pockets reply (`no_reply`): it fails if `bitsnoop_formula` stops translating, since an untranslatable condition is assumed true.
- `skill_lockpick` covers native door locks and a dialog lock (G1380362, DC 43).
- The `== 128` / `== 256` sites have no scenario: checked in the built `G1420001.d` (state s143 branches on `OR(4) Class(PlayerK,1)` and `OR(4) Class(PlayerK,22)`, 2026-12-01).
- `stat_roll_dagger` covers STAT_ROLL: Dagger (G1350001 s8, STR difficulty 1 -> DC 11) is unimpressed with every member at STR 10 and impressed once Player3 alone has STR 11. Dagger and Hototo are not ARE actors (GPL 133's encounter dialogs S133xxxx create them next to Player1 and `SetDialog` Dagger), so the scenario spawns D1C00198/D1C00202 itself and sets the dialog; GF009 = 1 keeps both branches from turning them hostile.
- `ability_roll_chains` covers a rolled ability check: Jasmine's chains (G0760063 s8, GPL 76@0x0347 `STR < RAND(19) + 1`, median 10) hold at STR 9 everywhere and snap once Player2 has STR 10.
- Both fail when `stat_roll_formula` / `_ability_roll_cmp` raise the DC by one (checked by mutation, 2026-12-01; trace vars `DTG1350001` / `DTG0760063` 8001 vs 8002 tell the branches apart).
- The gpl031 STAT_ROLL site is never built (its non-halfling branch sits behind a race test assumed true): [stat-roll-gpl031-scenario](/tasks/stat-roll-gpl031-scenario.md), blocked by [race-field-tests](/tasks/race-field-tests.md). gpl151 (CHA, DC 16) has no scenario: [stat-roll-gpl151-scenario](/tasks/stat-roll-gpl151-scenario.md).
