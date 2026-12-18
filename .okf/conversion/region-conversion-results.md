---
type: report
title: "Region conversion results"
description: "What Phases 0 and 1 produced (decoding, 32 areas, actors, exits) and the known gaps."
status: draft
tags: [areas, phase-1, results]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §3 (removed; content moved here)"
---

# Region conversion results

How it works: [Area conversion](/conversion/area-conversion.md), [Actor conversion](/conversion/actor-conversion.md).

- All DS1 and DS2 images decode (0 failures), plus VOC → WAV. DS1 GPL disassembles 250/250 (DS2 258/350: [task](/tasks/ds2-gpl-disassembly.md)). Records → JSON.
- 32 DS1 regions → GemRB areas `D1RG<hex>`: 3x scale, cropped to the used bounds; walls and scenery baked into the background; search map from GMAP (terrain.2da: 1 walk, 2 blocked/see-through, 3 walk/opaque, 0 blocked).
- 244 actor types: CRE patched from demo `rabbit.cre`, type-3 BAMs `Dnnnn[G1|G1E]`, anim IDs 0x7000+, script name `DS<oid>`. **Sprite orientation rule** ([sprite-orientation-audit](/tasks/sprite-orientation-audit.md), 2026-12-02): every SEGOBJEX object `BMP ` (creatures, single-image NPCs, scenery, doors, items' ground sprites, placed effects) stores its DS1 RLE rows top-down, the opposite of the bottom-up order `dsimg.decode` uses (which is right only for TILE and some DS1 WALL frames, see `dsimg.wall_upright`; the user judged that rule mostly right on 2026-12-11, but D1RG02's SW-NE canyon rims still look mirrored left-right, and that was left unfixed because the areas are to be re-rendered from 3D ([ds1-canyon-edges-upside-down](/tasks/ds1-canyon-edges-upside-down.md)); [image-orientation-by-encoding](/tasks/image-orientation-by-encoding.md), 2026-12-08, found RESOURCE/GPLDATA RLE images top-down too, and DS2/DSO PLNR/PLAN frames upright as decoded, so the flip is RLE-only: `dsimg.upright`). So every object consumer decodes with `dsimg.decode_object` / `decode_all_objects` (sprites.py, region.py scenery in the background, doors.py, items.py ground icons). Nothing in the data marks it: frame headers, RLE span records, OJFF flags and SCMD record flags are the same for both looks; the rule comes from the contact sheets (`tools/sprite_sheet.py pairs|upright`), where scenery that had looked plausible either way (chests, walls) reads clearly upright only flipped (a cactus, a flowering plant, a brazier on its foot, a man at a window), and agrees with OpenDS region-render, which flips every entity sprite. Portraits, the start-menu ICONs and CINE BMP 3 are flipped separately in their own converters. The OJFF anchor (hot spot) is the int16 pair at +2/+4 (+0 is the flags word, 0 or 0x10); actors.py, sprites.effect_bam and region.py read it at +0 until this audit, which misplaced static NPCs, the scenery drawn into backgrounds and the boxes of item piles and object triggers. DS1 sprites have only stand and walk frames (SCMD-2 layout, 15 frames; a dead combatant becomes a corpse scatter), so `sprites.creature_bam` makes die = stand then a lying frame (the east stand frame turned 90 degrees, mirrored for the west half) and sleep/twitch = the lying frame; get-up plays die reversed.
- Party figures (pc-animation, 2026-12-02): DS1 draws each PC as `OJFF` 300-313, the 14 race and sex figures in portrait order (human M/F, dwarf, elf, half-elf = the humans' BMPs, half-giant, halfling, mul M only, thri-kreen F only; SCMD 174, the same 15-frame layout; dsun-exe-reference "The map icon"). `ActorBuilder.pc_figures` writes them as `DPCnn[G1|G1E]` with animation IDs `rules.PC_ANIM_BASE` 0x6F00 + figure (`rules.pc_figure`); the pregens set CRE +0x28 from race and sex, chargen sets `IE_ANIMATION_ID` from `races.2da` `ANIM_M`/`ANIM_F`. The demo's 0xC800 (CHMB1) and its stand placeholders are gone; the demo's `protagon.cre` (harness party 0) is overridden with figure 0. Pitfall: GemRB sets `IE_MOVEMENTRATE` from `moverate.2da`, else from the animation's walk cycle frame count (`Actor::SetAnimationID`): the 4-frame DS walk made the PCs walk at 4 instead of CHMB1's 9 and failed four timing scenarios, so Stage A appends the figures to `moverate.2da` at 9 (`actors.PC_SPEED`) and gives them circle size 2 (`PC_SPACE`) like 0xC800. NPC creatures still move at their 4 (or 1 for static sprites) frames.
- 50 exits from MAS move triggers whose handler does `TELEPORT(32766, region, x, y)`: travel region + `Exxx_yyy` entrance. 78 since 2026-12-03: `exits.handler_teleport` follows IF branches and CALL_LOCAL routines for DS1 too (stairs and sewer prompts, the locked grate; [ds1-exits-follow-calls](/tasks/ds1-exits-follow-calls.md)). Click-verified. Since 2026-11-27 the region runs the handler as its script instead of a fixed destination (side effects and conditions kept; [Translator internals](/translation/translator-internals.md)).
- Verified in GemRB: areas load, walking/pathing/fog work, sprites render, exits work, dialogs start.

## Known gaps (each is a task)
| Gap | Task |
|---|---|
| Doors: done 2026-11-26 (WED/ARE doors, SET_DOOR, arena gate); actor-hosted doors remain | [Doors as IE doors](/tasks/doors-as-ie-doors.md), [Using doors](/tasks/door-use-semantics.md) |
| No wall occlusion polygons | [Wall occlusion](/tasks/wall-occlusion.md) |
| 12 regions had exits behind deeper logic: 30/32 areas reachable since ASK_YES_NO (2026-11-26; `tools/reach.py`); castle 1C/1D wait for the other-object register | [Exits behind logic](/tasks/exits-behind-logic.md) |
| The party is the demo protagonist | [DS1 party and chargen](/tasks/ds1-party-chargen.md) |
| Background palette cycling: done 2026-12-10 (all DS1 ranges: boot 1-15 and 240-248, each region's two RDAT ranges in 224-239; one ARE animation per tile and range, `plain/areasrc.cycle_animations`); static actor sprites cycle the same ranges since 2026-12-11 (`sprites.palette_cycle`, one common loop); creature sprites cycle none. DS2 since 2026-12-17: boot 1-5, 6-10, 11-15, 16-23, 24-31 (delay 1, no fire ramp) and a slot-5 range for regions 55, 58, 60, 61-63 (`sprites.DS2_BOOT_CYCLES` / `DS2_REGION_CYCLES`, from DSUN.EXE; region 63's lava 40-47 is most of D2RG3F) | [Palette cycling 224-239](/tasks/palette-cycling-224-239.md), [Actor sprite region cycles](/tasks/actor-sprite-region-cycles.md), [DS2 palette cycling](/tasks/ds2-palette-cycling.md) |
| The build is 1.2 GB of uncompressed TIS | [Build size](/tasks/build-size.md) |
