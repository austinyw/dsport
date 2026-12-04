---
type: reference
title: 'GemRB asset creation notes'
description: 'Facts for making new art and data for GemRB: creature animation types and BAM layout, the clown-colour palette for rendered models, BAMv2, animfps.2da, strings and dialogs, area tools, fonts, provenance; from the GemRB wiki and the engine source.'
status: draft
tags: [gemrb, art, sprites, bam, palette, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
sources:
  - id: wiki-asset-notes
    resource: https://github.com/gemrb/gemrb/wiki/Asset-creation-notes
    title: 'GemRB wiki: Asset creation notes (read 2026-12-02; last edited 2026-04-11)'
  - id: wiki-sprite-workflow
    resource: https://github.com/gemrb/gemrb/wiki/Production-workflow-for-sprite-creation
    title: 'GemRB wiki: Production workflow for sprite creation (read 2026-12-02; last edited 2025-07-04)'
  - id: charanimations
    resource: 'D:\Downloads\gemrb\gemrb-wt\ship\gemrb\core\CharAnimations.cpp'
    title: 'GemRB 0.9.5 CharAnimations (the shipped engine)'
---

# GemRB asset creation notes

Collected for [Phase 6: new art](/tasks/phase-6-art.md) and [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); reuse for any task that makes new BAMs, palettes, strings or areas. Engine internals: [GemRB reference](/reference/gemrb-reference.md) and the local GemRB bundle `D:\Downloads\gemrb\gemrb\.okf\` (it has nothing on character animations as of 2026-12-02).

## Creature animations (engine source, 0.9.5)
- The avatars.2da TYPE picks the file and cycle layout (`CharAnimations::GetAnimResRef`, type macros in `CharAnimations.h`; IESDP: https://gibberlings3.github.io/iesdp/file_formats/ie_formats/ini_anim.htm). Stance IDs: 0 attack, 1 awake, 2 cast, 3 conjure, 4 damage, 5 die, 6 head turn, 7 ready, 8 shoot, 9 twitch, 10 walk, 11-13 attack slash/backslash/jab, 14 emerge, 15 hide, 16 sleep, 17 get up.
- IE orientations: 16, 0 = S, clockwise (2 SW, 4 W, 6 NW, 8 N, 10 NE, 12 E, 14 SE). Most types store 8 (orient/2) and fill the odd ones from the neighbour.
- **Ours today: TYPE 21 `IE_ANI_TWO_FILES_5`** for the DS1 creatures and party figures (`tools/sprites.py` `creature_bam`): `<prefix>G1` (walk, ready, stand, damage, die, sleep, get-up) + `<prefix>G2` (attack, shoot, slash/backslash/jab, conjure, cast), 9 cycles per stance (orient 0-8, GemRB mirrors 9-15). The attack cycles follow DS1's SCMD action 4/5 slots, whose flag-0x20 records draw from the combat BMP = BMP number + 1 ([creature-attack-sequence](/tasks/creature-attack-sequence.md)). Static objects stay TYPE 3 `IE_ANI_TWO_FILES` (`<prefix>G1` + `G1E`, 48 cycles = 6 groups x 8 directions, attack shares the stand cycle).
- **The pilot's 3D-rendered creatures: TYPE 9 `IE_ANI_TWO_FILES_3`** (still right for creatures without equipment) (IWD style, `AddMMRSuffix`, `mirror=false`): one BAM per stance, `<prefix><suffix>` for orient 0-9 and `<prefix><suffix>E` for 10-15, cycle = orient/2 (0-7, so a file needs cycles up to 7), no code mirroring (east is rendered, which keeps the light on the correct side). Suffixes: `A1` attack/slash/backslash, `A2` jab, `A4` shoot, `SD` awake/ready, `CA` conjure, `SP` cast, `SC` head turn, `GH` damage, `DE` die, `GU` get up/emerge, `SL` sleep, `TW` twitch, `WK` walk (hide has none). Variants: `TWO_FILES_3B` (16, e.g. MBBM), `TWO_FILES_3C` (22, e.g. MWDR).
  - In the port (pilot): `HIDE` loads the bare prefix (`<prefix>`, `<prefix>E`), so a TYPE 9 animation is 28 BAMs. Now (TYPE 6, below): `gemrb/sprite3d.json` maps avatars.2da ids to rendered prefixes and a gear size letter; `build_game.py` adds an entry's 28 body BAMs, its `WP<size>*` overlays and its TYPE 6 row only when all body BAMs are in `paths.SPRITE3D` (`$DS_SPRITE3D`, default `build/sprite3d/bam`), and `check_anims.py` checks every such entry for all stances.
- **Since sprite3d-equipment-overlays (2026-12-03) the rendered figures use TYPE 6 `IE_ANI_TWENTYTWO`** (BG1/IWD character style, `AddMHRSuffix`), not TYPE 9: it is the only type with all three equipment parts (weapon, shield, helmet; `GetTotalPartCount` + 3) *and* 8 rendered directions with no code mirroring. `IE_ANI_FOUR_FILES` (BG2) draws the weapon only; `IE_ANI_CODE_MIRROR` (VHR) has all three but mirrors the east half in code, so the light would flip side.
  - Body files (`<prefix><suffix>`, `E` for orient 10-15, cycle = first + orient/2): `G1` walk 0, ready 8, awake 16, two-weapon ready 24, head turn 32, damage 40, die/get up 48, twitch 56, sleep 64; attacks by `WeaponType` 1H/2H/2W: slash `A1`/`A2`/`A7`, backslash `A3`/`A4`/`A8`, jab `A5`/`A6`/`A9`; shoot `SA` bow, `SX` crossbow, `A1` sling; `CA` cast 0 and conjure 8; hide the bare prefix. 28 BAMs per body, 26 per gear item (no hide file).
  - Overlays (`GetMHREquipmentRef`): `WP<size><code><suffix>[E]`, the same suffix and cycle as the body's current stance; `<size>` is the avatars.2da `SIZE` column (must not be `*`, or no equipment is drawn), `<code>` the 2-character ITM animation code (0x22) of the equipped weapon, the shield (offhand, 1H) or the helmet. A two-weapon offhand would be `WQ<size><code>O<suffix>` (9 characters with `E`: truncated, not supported). A missing overlay BAM is silent (not an error), so an item without rendered gear just does not show.
  - Draw order `zOrder_8[orient/2]` (parts 0 body, 1 weapon, 2 offhand, 3 helmet): e.g. south `0 3 2 1` (all over the body), west `1 0 3 2` (the weapon, in the far hand, under the body). The renderer holds the body out of each gear pass, so the order matters only for gear pixels in front of the body in a direction that draws that part first.
  - With avatars.2da `PALETTE` 0 the overlays are recoloured like the body (`SetupPaperdollColours` per part palette), so gear BAMs use the same clown-colour layout. **But** GemRB (0.9.5 and master) passes the part's `PaletteType` value (WEAPON 5, OFFHAND 6, HELMET 7) as the byte number, so the shift clamps to 31 and every gear part gets gradient 0 (1 if bit 31 is set): item colour effects (opcode 7, 0x1_/0x2_/0x3_) do not show ([upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md), 2026-12-04).
  - `items.py` writes BG1's codes per item type (`ANIM_CODE`: `S1` long sword, `SS`, `AX`, `MC`, `DD`, `SP`, `HB`, `QS`, `BW`, `CB`, `SL`, shields `D3`, helmets `H1`); DS animations of other types ignore them. Armour stays without a code: its first character picks the body's armour level (`Inventory::EquipItem`).

## BAM and palette
- BAMv1: all frames share one 256-colour palette. **Index 0 = transparent, index 1 = shadow.** BAMv2 (PVRZ, true colour) is supported by GemRB and NearInfinity (https://github.com/gemrb/gemrb/issues/1099).
- **Clown colours for rendered models** (wiki): palette entries 0 transparency, 1 shadow, then 7 ranges of 12: metal (2-13), minor (14-25), major (26-37), skin (38-49), leather (50-61), armor (62-73), hair (74-85); "_All_ the other colors after hair will get ignored." Render each part in a grey/one-hue gradient by luminosity: the hue "does not matter", the engine replaces each 12-entry range with the CRE's colour from `pal16.bmp` (the 12-column palette named by gemrb.ini `Palette16`). Valid indices per stat: `clowncol.2da`. Gradients are combined with the area lightmap, so keep them simple two-colour, varying luminosity.
  - **The engine differs from the wiki** (checked in `CharAnimations.cpp` `SetupPaperdollColours`, 2026-12-03, sprite3d-clown-colours): the ranges start at index **4**, not 2: role r (metal 0, minor 1, major 2, skin 3, leather 4, armor 5, hair 6) fills **4+12r .. 15+12r** (metal 4-15 … hair 76-87). Each range is its `pal16` row, **lightest first** (column 0 lightest, 11 darkest). Index 1 is set to the shadow, 2-3 stay black, 88-255 are filled with copies of the minor/major/metal/leather/skin ranges, and the whole BAM palette is replaced, so a clown BAM should use only 0 and 4-87.
  - Recolouring needs avatars.2da **PALETTE `0`** (or empty): `1` keeps the BAM's own palette, any other value loads `<prefix>_<value>` as a fixed palette (`SetupColors`). Colour stats 208-214 (`IE_COLORS`) trigger `pcf_color`, so `SetPlayerStat` recolours at once.
  - In the port: `render_sprites.py` gives each material a role (its Blender viewport colour is the role's ID colour) and renders a second, Workbench flat pass (`<frame>_id.png`, no AA, no dither); `sprite3d.py bam` puts each pixel in its role's range by lit luminance, stretched over that role's 1-99th percentile across all frames, so the figure keeps its shading under any colour. `--free-palette` writes the old quantized palette (needs PALETTE 1). Scenario `tests/scenarios/pilot/sprite3d_clown.json`.
- Colour stats (CRE and `GemRB.SetPlayerStat`, e.g. `IE_MAJOR_COLOR`): metal, minor, major, skin, leather, armor, hair. Minor, major, skin and hair are player-chosen; metal, leather and armor usually come from equipment effects.
- Playback is 15 fps by default; override per animation in `animfps.2da` (example `demo/override/animfps.2da`).
- Inventory icons: frame 0 normal, frame 1 the larger drag icon with its centre at the image centre (PNG works for the icon but not the drag frame). Loot piles: a BAM whose outline colour sits at the shadow index (the engine uses it for hover).

## Sprite production (wiki workflow)
Blender model and animation (MakeHuman body), pure-green background, frames exported as BMP, Clint Bellanger's isometric render script (http://clintbellanger.net/articles/isometric_tiles/) set to angle -22.5 and range(0,9), orthographic camera (TODO on the page: X 45, Y 0, Z 45 matches the originals), BAMs assembled in DLTCEP (Import many, Merge BAM, Center frames, transparency index, Minimalize frames). Related: IE-AutoSpriter Blender add-on https://github.com/Incrementis/IE-AutoSpriter-, guide https://github.com/ArtemiusI/IE-Animations/tree/main, Palette Studio https://dietinghippo.itch.io/palette-studio, iesh BAM Composer https://github.com/gemrb/iesh/blob/master/bam_composer. We script render to BAM ourselves instead of DLTCEP (`tools/blender/`, `ie.formats.write_bam`).

## Other assets (wiki)
- Strings: `dialog.tlk` by strref; NearInfinity Edit > String Table (set the "Has text" flag) or `weidu --game demo/ --traify-tlk`. Dialogs: WeiDU D source, `weidu --game demo/ x.d`. (The port generates its own TLK and DLGs: [repository layout](/reference/repository-layout.md).)
- Areas: DLTCEP is the most complete editor (copy the ARE and TIS into the host game's data to edit polygons, travel regions, traps, infopoints, search maps). Guides: http://www.simpilot.net/~sc/dltcep/areamaking/main.htm (old), https://www.gibberlings3.net/forums/topic/38344-area-creation-an-overview/ (newer). The page has no TIS/WED/MOS or lightmap/height/search map specs.
- Fonts: TTF works with problems; BAMv1 fonts are the workaround (render glyphs black on white, white to alpha 0, PNG, NearInfinity, BAMv1).
- PNG size: https://tinypng.com/. Upstream demo assets: provenance in `REUSE.toml` (`reuse lint`), big files via the gemrb-assets repo and `cmake/fetch-demo-data.cmake`, regenerate `chitin.key` with `python tools/demo_key_file.py demo`. Only relevant if we contribute assets upstream.
- Not covered by either page: sounds/music, portraits, GUI layout, resref rules, avatars.2da columns, shadows under creatures.
