---
type: decision
title: "Dark Sun way or GemRB way"
description: "The port's policy on keeping Dark Sun behaviour vs taking the GemRB/BG2 way, and a table of every area where the two differ, each marked deliberate or to fix."
status: draft
tags: [fidelity, decisions, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Dark Sun way or GemRB way

## Policy (user, 2026-11-27)
- **Content and look: Dark Sun.** Areas, scripts, dialogs, items, races, classes, art, fonts, music and the dialog/start/store windows follow the original.
- **Rules numbers: Dark Sun where DS1 defines them** (THAC0, saves, HP/CON, XP table, level cap 9 (DS2: 15), item stats). **BG2 systems fill the gaps** where DS1 has none (weapon proficiencies, thief-skill points, chargen screens, stores, journal, skill checks).
- **Controls and engine mechanics: GemRB/BG2.** Clicks, real-time-with-pause combat, party movement and display, pause, store UI layout.
- **Clear DS1 bugs are fixed** and each fix is noted in the concept that covers it (e.g. the XP-row dips in [Character rules](/gameplay/character-rules.md)).

See also [Port decisions](/decisions/port-decisions.md), [Click interaction model](/decisions/click-interaction-model.md), [Combat model](/decisions/combat-model.md).

## Where the port departs from Dark Sun

| Area | Dark Sun | Port | Status |
|---|---|---|---|
| Combat | Turn-based tactical combat | GemRB real time with pause | Deliberate (user, 2026-11-23): GemRB plays this way natively |
| Magic and psionics | DS spell and psionic systems | GemRB spells + innate SPLs and variables | Deliberate stand-in; real psionics in [psionics-ds1-rules](/tasks/psionics-ds1-rules.md) and its follow-ups |
| Interaction | Separate USE, LOOK, TALK commands; use-item cursor | One BG2 click (talk, else USE, else LOOK); USEWITH as item-gated replies | Deliberate (user, 2026-11-24): no new UI modes |
| Interaction distance | Handlers test NEXTTO: the party must stand next to the object | Walk up on click, then act (info points via `TRAP_USEPOINT` + `WalkedToTrigger`; `NEXTTO` translated) | Fixed (2026-11-29, [nextto-adjacency](/tasks/nextto-adjacency.md)) |
| Party on the map | One leader figure while exploring, all members in combat | Every member always shown | Deliberate (user, 2026-11-27): GemRB way |
| Party size | At most 4 | GemRB default 6 | To fix ([max-party-size-4](/tasks/max-party-size-4.md)) |
| Movement | Walk | Jog by default | Deliberate (user, 2026-11-24); toggle in [walk-jog-toggle](/tasks/walk-jog-toggle.md) |
| Rules numbers | DS1 exe formulas | Same (THAC0, saves, racial saves, HP/CON, XP, cap 9) | Kept DS; XP-row bugs fixed (deliberate) |
| Weapon proficiencies, thief skills | No player choices | BG2 model (slots, stars, skill points) | Deliberate (user, 2026-11-26): fills a gap |
| Gladiator | No non-proficiency penalty (2e DS) | Fighter kit, penalty applies | To check and fix ([gladiator-weapon-mastery](/tasks/gladiator-weapon-mastery.md)) |
| Chargen | DS1 screens and options | DS1 options on BG2 screens; pre-generated parties first | Deliberate (user, 2026-11-26) |
| Skill checks | Few or none | IE skill checks added | Deliberate (user, 2026-11-26), [skill-checks](/tasks/skill-checks.md) |
| Journal | No quest journal | BG2 journal entries | Deliberate addition ([journal-quest-tracking](/tasks/journal-quest-tracking.md)) |
| Field item identification (Lore) | No lore stat, identify spell or psionic power; only Kel/Algernon identify | BG2 `lore.2da` (3/lvl preserver/thief/psionicist, 1/lvl others) + `lorebon.2da` (INT/WIS); inventory auto-identifies at `IE_LORE >= LoreToID` | Deliberate addition ([party-lore-rule](/tasks/party-lore-rule.md)) |
| Stores | DS SHOP screen | IE STO + BG2-layout store window | Deliberate; look to match DS ([store-window-look](/tasks/store-window-look.md)) |
| Dialog window | DS look and fonts | GemRB/demo look | To fix ([dialog-window-look](/tasks/dialog-window-look.md), [darksun-fonts](/tasks/darksun-fonts.md)) |
| Player name in replies | DS used the player name as a reply | Same: `<CHARNAME>` is the talking PC's name | Fixed ([charname-reply-token](/tasks/charname-reply-token.md)) |
| Start menu | DS1 menu (WIND 3000): START GAME / CREATE CHARACTERS / LOAD SAVED GAME / EXIT TO DOS in fiery lettering | Same entries and lettering on BG-style stone buttons under the DS1 title card; Start game opens the pregen party picker; Load disabled | Fixed ([startup-menu](/tasks/startup-menu.md)); load screen still to do ([start-menu-load-game](/tasks/start-menu-load-game.md)) |
| Overall UI | DS panels | Demo placeholder UI | Deliberate goal: a DS/BG2 mix ([ui-mix](/ideas/ui-mix.md), [ui-mix-layout](/tasks/ui-mix-layout.md)) |
| Art | Original resolution | 3x upscaled placeholders | Deliberate (user, 2026-11-23); replaced through [art-upscale-trial](/tasks/art-upscale-trial.md) and the sprite3d tasks |
| Sprite colours | Region tint and palette cycling | Region palette per placed sprite (GPLDATA PAL <region>), PAL 1 for PCs, spawned creatures and effects; the fire ramp 240-248 cycles as BAM frames (DS1 only; DS2 cycles its own boot and region ranges, no fire ramp) | Tint done ([sprite-palettes](/tasks/sprite-palettes.md)); fire done ([sprite-palette-cycling](/tasks/sprite-palette-cycling.md)); 224-239 to fix ([palette-cycling-224-239](/tasks/palette-cycling-224-239.md)) |
| Walls | Actors drawn behind walls | Actors drawn over baked-in walls | To fix ([wall-occlusion](/tasks/wall-occlusion.md)) |
| Music and sound | XMI music, VOC effects | None | To fix ([music-and-sound](/tasks/music-and-sound.md)) |
| Cinematics | CMAT pictures and the ending | None | To fix ([cinematic-requests](/tasks/cinematic-requests.md)) |
| Line of sight cells | UNBLOCK_SIGHT changes sight only | Not translated | To fix ([block-sight-cells](/tasks/block-sight-cells.md)) |
| Traps | Scripted traps | Not translated | To fix ([trap-requests](/tasks/trap-requests.md)) |
| Two-weapon to-hit (DS2) | A non-ranger with two melee weapons gets +1/+2/+3 to hit at DEX 5/4/3 (DSUN.EXE 0x5DE34; probably a sign bug) | No two-weapon change | Deliberate (user, 2026-12-15), [ds2-two-weapon-low-dex-bonus](/tasks/ds2-two-weapon-low-dex-bonus.md) |
| Esc | No pause menu | Esc pauses and opens a menu | Deliberate (GemRB way) |
| Dialog randomness in tests | RandomNum | Pinned in traced builds | Test-only; DS_TRACE=0 builds roll normally |

Every "to fix" row has a task; the deliberate rows need no work.

## Rules where DS1 and BG2 differ (audit, 2026-12-05)

From [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md). Sources: **M** = DS1 manual (`games/Dark Sun/Manual.pdf`, PDF page given), **C** = DS1 cluebook (`Cluebook.PDF`, PDF page given), **CF** = opends `docs/reference/combat-flow.md` (DSUN.EXE disassembly, section given), **G** = GemRB source on `gemrb-wt/ship`. "Way" applies the policy above: DS numbers and systems where DS1 has them, BG2 where DS1 has none, and at least as deadly as DS1 ([BG2-like rules](/ideas/bg2-like-rules.md)). Rows already settled in [Character rules](/gameplay/character-rules.md) (THAC0, saves, HP/CON, XP table, level cap, STR, scroll learning, difficulty) are not repeated.

| Area | DS1 | BG2 / GemRB | Port now | Way | Task or reason |
|---|---|---|---|---|---|
| Level-up | Automatic when the XP is reached (M p15 "they advance automatically"); a "Training" box then offers new spells or psionic powers to pick (M p5) | Level-up button and screen (HP, THAC0, saves, proficiencies, skills; priests know every spell of their level, mages learn from scrolls) | BG2 screen; HP rolls at every slider (`PatchSetupHP`) | BG2 screen (a gap DS1's auto-advance does not fill with choices for proficiencies and skills); DS spell picks, see the next row | [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md) (works for every class); picks in [ds-spell-known-casts](/tasks/ds-spell-known-casts.md) |
| Spell memorisation | No memorising: a caster casts any known spell, up to a number of casts per spell level per rest (M p9 "The maximum number of spells that the player character can cast before resting is determined by his or her level", table on printed page 91); known spells are picked at Training | Memorise each copy into a slot; GemRB also has a sorcerer-style book for any book type (`Spellbook::sorcerer`) | BG2 memorisation (the `MXSPL*` counts are DS1's) | DS (DS1 has the system); open question for the user in the task | [ds-spell-known-casts](/tasks/ds-spell-known-casts.md) |
| Resting | Only at a fire ring (M p5 "Safe places to rest are depicted by a fire ring"; C p14 "A fire ring lies on the floor. The party can rest here."); 8 h pass (C p12, the arena slave pens); cure spells are cast on the wounded automatically, spells and PSPs fully restored (M p5); DSUN.EXE's rest (segment 38 entry 0, file 0x8066d) sets every conscious member's HP to its maximum and PSPs to theirs, revives the unconscious, restores drained STR, and with a cleric or druid of level 5+ (druid 7+ for poison) cures conditions; a member poisoned when the rest starts takes 1000 damage (decoded 2026-12-10, [rest-healing-ds1-decode](/tasks/rest-healing-ds1-decode.md); yuan-ti `GameWorld.Rest` agrees) | Rest anywhere without enemies near; rest heals to full (G `Game::RestParty`, hp 0 = full heal) and can repeat until healed | DS1 (2026-12-08): no area has AT_CAN_REST_INDOORS (`build_game.py`), so the Rest button says "You may not rest here"; a click on a fire ring (objects 1307 and 1310, the two DSUN.EXE rests on use; `Obj<id>_n` info points, `bafbuild.rest_ring_block`) runs `RestParty()` (no checks) out of combat and says "No resting during combat." in it, as DSUN.EXE does; inns rest through DSStore rooms; scripted story rests unchanged. GemRB's full heal, which is DS1's HP rule too. DS2 still rests anywhere | DS: fire rings and inns only (user, 2026-12-06); full heal = DS1, so no choice left (2026-12-10); rest cures and the poison hit ([ds1-rest-cures-poison](/tasks/ds1-rest-cures-poison.md), 2026-12-11): the hit is plain 1000 damage (seg 5 entry 0x18da) from conditions noted before the cures, and the port's Poison already kills when the rest's 8 hours pass; a living cleric or druid of level 5+ casts Cure Disease on every member after any rest (BALDUR `PartyRested()` blocks), the only DS1 rest cure whose condition outlasts 8 hours in the port | [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md); clock done ([rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md)) |
| Encumbrance | Item refused above the max press; no slowdown (exe) | Speed halved above the allowance | Allowance = DS max press | Done | [ds-encumbrance-rule](/tasks/ds-encumbrance-rule.md); refusal: [ds-carry-refusal](/tasks/ds-carry-refusal.md) |
| XP sharing | A hostile's XP (charrec +4) divided by `party_count()`, which counts **every occupied** party slot, dead ones included (DS1 ovr10 entry 6, file 0x5ea09: slots 0-3 with STATE `0x360:0xc36+3*i` != 0, no status test); each slot is then paid only if its combat status is <= 2, so the dying (3), dead (5) and annihilated (8) get nothing and **their share is lost** (ovr22 entry 12, file 0x6b817: `cmp [obj+0x1c],2; jg skip`, also needs party allegiance bit `+0x1d & 1`); the payer splits again by a per-PC count (multi-class, M p12 "All experience is divided equally"), caps XP at 2,000,000,000 (xp-share-dead-members, 2026-12-06) | Divided among the living members only and paid to them (G `Game::ShareXP`, `GetPartySize(true)`; `STATE_DEAD` skipped); multi splits | GemRB, CRE XP = charrec +4 | DS: divide by all party members, pay the living (deadlier: a dead member's share is lost); needs a port change, GemRB has no option | [xp-share-ds-divisor](/tasks/xp-share-ds-divisor.md) |
| Death and dying | 0 HP = unconscious ("dying", status 3), -10 or less = dead (M p15); HP floors at 0, damage >= HP + 10 kills outright (CF 7). Party death ends the game | DS1's band (2026-12-07): 0 to -9 HP unconscious, bleeds 1 HP per round, healing above 0 wakes; -10 or one hit of HP + 10 kills (`DSDeathBand.py` + `DSDEATH<n>.baf` from `tools/dsdeath.py`, both games) | GemRB: 0 HP = dead | User chose DS1's band (2026-12-06) | [death-unconscious-band](/tasks/death-unconscious-band.md); game over: [ds-party-death-screen](/tasks/ds-party-death-screen.md) |
| Raising | Raise Dead (priest L5, SPIN 136) costs 1 CON per raise; CON caps the number of raises (M p10). Only the Tanelyv healing chamber and the Genie raise for free (C p59) | Raise Dead and Resurrection cost no CON | Raise Dead `DSSP136` (2026-12-10): non-elves only, the Athas resurrection survival roll by CON (Campaign Setting p137), 1 CON per raise, refused at CON 1, a failed roll bars it from that corpse (`tools/spells.py` RAISE_*, scenario `raise_dead_con`). Nobody casts it yet; the free Wyrm/Genie raises are not ported | DS | [raise-dead-con-loss](/tasks/raise-dead-con-loss.md) |
| Critical hits | Natural 20 always hits, natural 1 always misses; damage is not doubled (CF 5, `apply_hit`) | Natural 20 doubles the damage (unless the target has crit protection) | DS (2026-12-08): `itemdata.2da` CRITMULTI 1 for every item type, so a critical deals normal damage (both games); the 20 still always hits | DS | [combat-crit-no-double](/tasks/combat-crit-no-double.md) |
| Flank and backstab | An attack from the direction the target was last struck from gets +2 to hit; a thief there with a small weapon gets another +2 and backstab damage x((thief level - 1) / 4 + 2), at most x5 (CF 5) | Backstab only when invisible (or with the "always backstab" option); no flank bonus | Stand-in (2026-12-08): an attacker whose target is attacking someone else gets +2 to hit (PCs: `DSRearAttack.py`; monsters and allies: the first block of DSDIFF, their race-slot script, `tools/rearattack.py`); none against a backstab-immune target; the shield is not ignored (no opcode does that per attacker); backstab still GemRB's | DS, stand-in: +2 when the target is attacking someone else (no facing, no upstream PR; user 2026-12-08) | [combat-flank-backstab](/tasks/combat-flank-backstab.md) |
| Morale | A per-round morale value orders turns and gates who acts (threshold 20); no morale-failure flee was found (CF 9) | Morale break makes a creature panic and flee | Every CRE morale 10, break 0: nobody ever breaks | Keep: neither game makes monsters flee on morale; turn order is real time in the port ([Combat model](/decisions/combat-model.md)) | None (reason given) |
| Surprise | No surprise roll; only a one-shot first-round flag (CF 3, 12) | No surprise round | None | Same in both | None (same) |

## Lethality check (rules-lethality-pass, 2026-12-10)
Every knob that could make the port softer than DS1 ("at least as deadly", [BG2-like rules](/ideas/bg2-like-rules.md)), with its value and source. Scenario `monster_stats_ds1` checks the live sample and the Balanced rows.

| Knob | Port value | Source | Verdict |
|---|---|---|---|
| Monster HP | CRE HP = DSUN.EXE character record HP (`monsters.json` `hp`, not the combat record's `combat_hp`, which differs on 69 records) | `ds1_parsers` (DSUN.EXE 7155:0000), `actors.ActorBuilder.build` | Same as DS1. All 245 built `D1C*.CRE` match their record (HP, XP, saves; THAC0 never better, AC never worse) |
| Monster THAC0 | DS THAC0 + the wielded weapon's star to-hit bonus, so the hit chance with the star equals DS1's | `actors.build`, user decision in [monster-proficiency-levels](/tasks/monster-proficiency-levels.md) | Same chance as DS1. Built range 5-20 never reaches the CRE clamp 1..25 |
| Monster AC | DS AC read as signed (`actors.ds_ac`) minus worn armour | combat record +0x1A | Same as DS1 (Vrock -5 live) |
| Monster attacks and damage | Character record attack halves -> CRE APR (max 10 halves = 5, the DS1 maximum, so nothing is cut); natural attacks merged into one weapon with the same mean damage per attack | `items.natural_attack`, `formats.apr_code` | Same as DS1 |
| Monster saves | DS saves as written at Balanced; save bonus -1 at Easy, +1 at Hard and Hideous (opcodes 33-37 in DSDIFE/H/X, [difficulty-player-accuracy](/tasks/difficulty-player-accuracy.md), 2026-12-11). GemRB's `difflvls.2da` SAVES row (-4/-2 at the two Easy columns) is inert: 0.9.5 adds it only on the 3rd-edition path | `difficulty.LEVELS` | Same as DS1 at Balanced |
| Luck | CRE luck byte 0 (the demo template had +3); `difflvls` LUCK row 0 everywhere | `formats.make_cre`, `difficulty.py` | No bonus either side |
| Difficulty | New game at slider 2 = CORE = Balanced: enemy damage +0 %, to-hit +0; Hard +25 %/+1, Hideous +50 %/+3, Easy -10 %/-1. Suppress Extra Difficulty Damage off. Hard adds enemy tactics (focus a PC below 35 % HP, casters step back before a cast); Hideous also goes for casters, retreats once below 25 % HP, aims area spells at clusters and casts the heaviest spell (DS1 and DS2 DSCOMBAT) | `build_game.py` darksun.ini, [difficulty-monster-tohit](/ideas/difficulty-monster-tohit.md), `tools/dscombat.py` "Difficulty tactics" ([difficulty-tactical-ai](/tasks/difficulty-tactical-ai.md)) | Balanced = DS1; only Easy is softer, by the player's choice |
| PC HP | Max die at level 1, then rolled; DS SetupHP (`PatchSetupHP`) rolls at slider 2 where GemRB gives the maximum below 3 | [Character rules](/gameplay/character-rules.md) | DS1's rule, no BG max-HP level-up |
| CON regeneration | `hpconbon.2da` REGEN_HP 0 for every CON | `rules.py` | None, as DS1 |
| Criticals | A natural 20 does not double damage | [combat-crit-no-double](/tasks/combat-crit-no-double.md) | DS1 and PHB (softer than BG, by user decision) |
| Death | 0 to -9 unconscious and bleeding, -10 dead | [death-unconscious-band](/tasks/death-unconscious-band.md) | DS1 |
| Morale | Nobody breaks | Morale row above | Neither game flees |
| Resting | Fire rings and inns only; the rest heals to full (GemRB `RestParty`, which is also DS1's rule) | [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md), [rest-healing-ds1-decode](/tasks/rest-healing-ds1-decode.md) | Same HP as DS1: DSUN.EXE's rest sets every conscious member's HP and PSPs to their maximum (decoded 2026-12-10). DS1's rest-time cures and its poison hit are not ported ([ds1-rest-cures-poison](/tasks/ds1-rest-cures-poison.md), proposed) |
| Raising | Raise Dead costs no CON yet | Raising row above | Open: [raise-dead-con-loss](/tasks/raise-dead-con-loss.md) |
| Creature types (resistances, +N weapon to hit, special attacks) | DS1 defenses converted (resist bytes, 0x78, 0x65, 0x62, MR); special attacks not | [monster-defenses](/reference/2e-dark-sun/monster-defenses.md) | Defenses done: [monster-defenses-ds1-tables](/tasks/monster-defenses-ds1-tables.md) (DS1 fire-elemental row swap fixed); DS2 still open |
