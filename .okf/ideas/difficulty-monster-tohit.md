---
type: idea
title: 'Difficulty raises monster to-hit'
description: 'User note (2026-11-26): on harder difficulty settings monsters should hit more often. Researched (2026-12-01): no native knob raises enemy to-hit; recommended route is a difficulty-gated ToHitModifier spell from a shared monster script. The user chose it (2026-12-02): to-hit -1/0/+1/+3 and enemy damage -10/0/+25/+50 % for Easy/Balanced/Hard/Hideous.'
status: draft
idea_state: accepted
tasks: [/tasks/monster-proficiency-levels.md, /tasks/difficulty-tohit-options.md, /tasks/difficulty-tohit-choice.md, /tasks/difficulty-monster-tohit-build.md]
tags: [rules, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Difficulty raises monster to-hit

User note while deciding [Monster proficiency by class and level](/tasks/monster-proficiency-levels.md): at normal difficulty monsters hit exactly as often as in DS1 (THAC0 offset by their star bonus); harder difficulties should make them more likely to hit.

State: **accepted** (user's decision below); the build is [difficulty-monster-tohit-build](/tasks/difficulty-monster-tohit-build.md).

## How difficulty enters combat in GemRB 0.9.5 (source: `D:\Downloads\gemrb\gemrb-wt\ship`)
- `GameData::GetDifficultyMod(row, difficulty)` (`gemrb/core/GameData.cpp:1017`) reads `difflvls.2da` row by index, column by the `Difficulty` enum: DEFAULT, EASY, NORMAL, CORE, HARD, INSANE. The GUI slider value `Difficulty Level` 0..4 becomes 1..5 (`Actor.cpp:1597`), so slider 2 (the port's default from chargen `FinalizePC`) is CORE.
- Rows used (`Actor.cpp:1621-1623`, `8093`): 0 DMG, 1 XP, 2 LUCK, 3 SAVES. No row touches THAC0, to-hit or AC.
  - **DMG** (`Actor.cpp:4302-4310`): percent added to damage dealt by attackers with EA > GOODCUTOFF (enemies) only. Shared table: -50 / -25 / 0 / +50 / +100. Disabled upwards by the "Suppress Extra Difficulty Damage" option (`noExtraDifficultyDmg`), which also drops the XP row.
  - **LUCK** (`Actor.cpp:3064`): added to `IE_LUCK` in `RefreshPCStats`, which runs only for actors with a player class (`Actor.cpp:2775`, `HasPlayerClass` at `11628`: `0 < class < classcount`). Our monster CREs have class 0 ([proficiency task](/tasks/monster-proficiency-levels.md), Context), so in the port **this row reaches only the party** (and classed NPC joinables).
  - **SAVES** (`Actor.cpp:3318`): added to saves of non-PC actors; the shared table's note says only IWD2 uses it, but the code applies it to any game whose table has the row. Shared values: -4 / -2 / 0 / 0 / 0.
- Luck in rolls: `Actor::LuckyRoll` (`Actor.cpp:10734`) adds the roller's luck to each die (clamped to 1..size, natural 1/20 kept for criticals) and subtracts the *opponent's* luck only when an opponent is passed. The weapon attack roll `LuckyRoll(1, 20, 0, LR_CRITICAL)` (`Actor.cpp:7440`) and the weapon damage rolls (`7465-7467`) pass no opponent. Saves add the saver's luck (`Actor.cpp:3237`).
- **So party luck never changes an enemy's attack roll.** Negative party luck at Hard makes the party miss more, deal less per die and fail saves more (1 luck = 1 point on the d20, 5%), which is the "slight malus to player hitting" of [Support difficulty settings](/tasks/difficulty-settings.md), not "monsters hit more".
- Other difficulty checks: chunking on party deaths above NORMAL (`4236`), level-up HP rolled instead of max above NORMAL (`6370`), disintegration above CORE (`5754`).
- Script triggers: `Difficulty(n[,mode])`, `DifficultyGT(n)`, `DifficultyLT(n)` compare `Difficulty Level + 1` (`Triggers.cpp:3572-3596`), live at runtime.

## Options
1. **Native difflvls only.** LUCK row negative at HARD/INSANE: party worse, monsters unchanged in to-hit. DMG row (already +50 % / +100 %) makes enemy hits hurt more, not land more often. Cost: one 2DA in `gemrb/override`. Does not meet the idea.
2. **Give monsters a player class** so the LUCK row reaches them: the same row value hits party and monsters alike (no per-side column), and a player class turns on `RefreshPCStats` for monsters (APR from wspatck, which the proficiency task avoids on purpose). Rejected.
3. **Baked CRE THAC0.** CREs are built once; difficulty is a runtime option the player changes any time. Not possible without per-difficulty CRE sets. Rejected.
4. **Difficulty-gated to-hit effect (recommended).** The translator writes two SPLs (opcode 54 `ToHitModifier`, permanent until removed, e.g. `DSDIFH` +N for Hard and `DSDIFX` +M for Hideous) and one shared BCS `DSDIFF` that every monster CRE gets in a free script slot (monsters use none of the class/race/general/default slots today; only the narrator uses override, `actors.py:355`). Blocks: `DifficultyGT(3)` and not yet applied (LOCALS var) -> `ApplySpellRES`; `DifficultyLT(4)` and applied -> remove (`RemoveSpellRES` or an opcode 321 remove-by-resource SPL); same for the Hideous step. Handles a mid-game difficulty change. Cost: a small change in `tools/actors.py` (script slot) plus a writer next to `traps.write_spl` (`tools/traps.py:36`), one BCS, a scenario that reads a monster's to-hit at two difficulties. Cheap per round (one script per monster, three short blocks).
   - Interaction with the proficiency task: none in the build. That task offsets THAC0 in the CRE so the *Balanced* chance equals DS1's; this effect is a runtime bonus on top, at Hard and above only. Stars, wspecial and APR are untouched.
   - Monsters only in the sense of "non-party CREs": a temporarily friendly creature also carries the bonus, which matters only if it fights the party, i.e. once hostile.
5. **Party AC malus at Hard** (effect on the PCs): same odds as option 4 against every attacker, but the record screen shows worse AC. Rejected as confusing.

## What BG2 does
Shipped `unhardcoded/bg2/difflvls.2da`: DMG -50 / -25 / 0 / +50 / +100, XP 0 everywhere, LUCK +6 at EASY (Novice) only, no SAVES row. BG2 never raises enemy to-hit by difficulty; harder settings only scale enemy damage (and HoF mode, a separate flag, forces INSANE and swaps in tougher creatures by script). For the [rules direction](/decisions/ds-vs-gemrb.md): the port can keep BG2's native damage and luck rows and add option 4 on top, the one non-native piece, because no table reaches enemy to-hit.

## Recommendation
Option 4 for monster to-hit (+2 at Hard, +4 at Hideous as a starting proposal), plus the native rows for the rest ([Support difficulty settings](/tasks/difficulty-settings.md): LUCK for the party-side malus/bonus, DMG as GemRB ships it or set to 0 if only to-hit should change).

## User's decision (2026-12-02)
- **Route:** option 4, the difficulty-gated to-hit effect from a shared monster script.
- **Monster to-hit by DS difficulty:** Easy -1, Balanced 0, Hard +1, Hideous +3.
- **Enemy damage (difflvls.2da DMG row):** Easy -10 %, Balanced 0 %, Hard +25 %, Hideous +50 %, replacing GemRB's -50 / -25 / 0 / +50 / +100 ("double damage seems whack"). The user may come back to both sets of numbers if the difficulty feels wrong: keep them in one place in the build.
- Not asked: how the four DS levels sit on GemRB's five columns (EASY, NORMAL, CORE, HARD, INSANE; the port's default slider 2 is CORE). That belongs to [Support difficulty settings](/tasks/difficulty-settings.md); the build task proposes a mapping.

## Question to the user (answered)See [difficulty-tohit-choice](/tasks/difficulty-tohit-choice.md).
