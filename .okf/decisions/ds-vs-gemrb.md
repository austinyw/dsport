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
| Stores | DS SHOP screen | IE STO + BG2-layout store window | Deliberate; look to match DS ([store-window-look](/tasks/store-window-look.md)) |
| Dialog window | DS look and fonts | GemRB/demo look | To fix ([dialog-window-look](/tasks/dialog-window-look.md), [darksun-fonts](/tasks/darksun-fonts.md)) |
| Player name in replies | DS used the player name as a reply | Same: `<CHARNAME>` is the talking PC's name | Fixed ([charname-reply-token](/tasks/charname-reply-token.md)) |
| Start menu | DS1 menu (WIND 3000): START GAME / CREATE CHARACTERS / LOAD SAVED GAME / EXIT TO DOS in fiery lettering | Same entries and lettering on BG-style stone buttons under the DS1 title card; Start game opens the pregen party picker; Load disabled | Fixed ([startup-menu](/tasks/startup-menu.md)); load screen still to do ([start-menu-load-game](/tasks/start-menu-load-game.md)) |
| Overall UI | DS panels | Demo placeholder UI | Deliberate goal: a DS/BG2 mix ([ui-mix](/ideas/ui-mix.md), [ui-mix-layout](/tasks/ui-mix-layout.md)) |
| Art | Original resolution | 3x upscaled placeholders | Deliberate (user, 2026-11-23); replaced through [art-upscale-trial](/tasks/art-upscale-trial.md) and the sprite3d tasks |
| Sprite colours | Region tint and palette cycling | Region palette per placed sprite (GPLDATA PAL <region>), PAL 1 for PCs, spawned creatures and effects; no cycling | Tint done ([sprite-palettes](/tasks/sprite-palettes.md)); cycling to fix ([sprite-palette-cycling](/tasks/sprite-palette-cycling.md)) |
| Walls | Actors drawn behind walls | Actors drawn over baked-in walls | To fix ([wall-occlusion](/tasks/wall-occlusion.md)) |
| Music and sound | XMI music, VOC effects | None | To fix ([music-and-sound](/tasks/music-and-sound.md)) |
| Cinematics | CMAT pictures and the ending | None | To fix ([cinematic-requests](/tasks/cinematic-requests.md)) |
| Line of sight cells | UNBLOCK_SIGHT changes sight only | Not translated | To fix ([block-sight-cells](/tasks/block-sight-cells.md)) |
| Traps | Scripted traps | Not translated | To fix ([trap-requests](/tasks/trap-requests.md)) |
| Esc | No pause menu | Esc pauses and opens a menu | Deliberate (GemRB way) |
| Dialog randomness in tests | RandomNum | Pinned in traced builds | Test-only; DS_TRACE=0 builds roll normally |

Every "to fix" row has a task; the deliberate rows need no work.
