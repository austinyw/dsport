---
type: task
title: 'Images: orientation follows the frame encoding (RLE flipped, PLNR/PLAN not), in one place'
description: 'dsimg''s RLE reader writes every RLE frame upside down except TILE and WALL, while PLNR/PLAN frames come out upright; decode_object flips every object frame, so DS2/DSO PLNR/PLAN objects (most of DS2''s OBJEX art) are drawn upside down in region renders and probably in the DS2 build''s areas, items, doors and creatures. Make dsimg return upright frames by encoding and chunk type, drop the per-tool flips, and re-dump the extract folders.'
status: draft
task_state: done
verify_none: 'art conversion only: checked by Stage A before/after file diffs, exact-flip checks against main''s build and hidden-desktop shots; the DS1 and DS2 gates pass'
priority: 2
size: M
depends_on: []
touches: [tools/dsimg.py, tools/dump_assets.py, tools/region.py, tools/sprites.py, tools/items.py, tools/doors.py, tools/portraits.py, tools/loadui.py, tools/startui.py, tools/cinematics.py, tools/dialogui.py, tools/storeui.py, tools/uimixui.py, tools/uimix_mockups.py, tools/sprite_sheet.py, .okf/reference/dark-sun-data-formats.md]
tags: [art, ds1, ds2, sprites, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T12:00:00Z
---

# Images: orientation follows the frame encoding

**Opened (user, 2026-12-08):** "rgn0f_obj.png is upside down, and on most maps the textures (not walls) on top of the background are flipped as well. i suspect that is the case across all games. most things in extract\ds1\img\resource\bmp look to be upside down."

## Findings (2026-12-08)
- **Rule:** with plain `dsimg.decode` (no flip), every RLE frame of a BMP/CBMP/ICON/PORT/CMAT chunk comes out upside down and every PLNR/PLAN frame upright. Checked by eye:
  - DS2 RESOURCE BMP 11000-11174 (unflipped sheet, labelled by encoding): all RLE upside down (the Lord Warrior text pages 11101-11138 show mirrored text; pictures 11004, 11009, 11011, 11015, 11157, 11164), all PLNR/PLAN upright (credits 11166-11174, pages 11103/11105/11114/11115, stills 11150-11163). `cinematics.DS2_FLIPPED` = {11157, 11164} are both RLE; the 39 other RLE images there are not flipped today (cf. [ds2-lord-warrior-pages](/tasks/ds2-lord-warrior-pages.md), [ds2-intro-cinematic](/tasks/ds2-intro-cinematic.md)).
  - DSO OBJEX BMP: PLNR 4044/4045 (throne), 4422-4424 (lamps), 4415 (mining machine), 4686/4695 upright unflipped; RLE 4073/4085/4095 (figures), 4200, 4597 upside down unflipped.
  - DS1 RESOURCE BMP are all RLE (105), so `extract/ds1/img/resource/bmp` (dump_assets, no flip) is upside down, as the user saw. The fix for [ds1-loadscreen-upside-down](/tasks/ds1-loadscreen-upside-down.md) (BMP 11004, RLE) was one case of this.
- **Exceptions:** TILE (RLE in all three games) and DS1 WALL (RLE) are right as `_rle` decodes them (bottom-up): `rgn2area` draws them unflipped and the built areas look right, and the user reports walls fine. Confirm tiles with one oriented tile in the shot below.
- **Encodings by game** (frames counted with `dsimg.decode(...).kind`): DS1 everything RLE. DS2 OBJEX BMP 2779 PLNR, 540 PLAN, 408 RLE; CBMP 130 RLE; RESOURCE BMP 181 PLNR, 11 PLAN, 55 RLE; ICON 285 PLNR, 92 PLAN, 23 RLE; PORT 178 PLNR; TILE all RLE. DSO is like DS2.
- **Why DS2 is affected:** `decode_object` / `decode_all_objects` flip every frame, so DS2 PLNR/PLAN objects come out upside down. Users: `region.py` (`_blit_obj`, used by `rgn2area` for both builds), `items.py` (icons), `doors.py`, `sprites.py` (creature/PC frames). `build_ds2.py` imports items, actors (sprites), doors via rgn2area. Not yet seen in the DS2 game: prove it with a shot first.
- **Ad-hoc flips today:** `loadui` (flipped), `startui` (ImageOps.flip), `cinematics` (CMAT flip; DS2_FLIPPED set), `uimixui`/`uimix_mockups` (flip if RLE: right), `portraits` (DS1 flip in its own code?), `dialogui`/`storeui` (no flip: DS1 RESOURCE BMPs are RLE, so check whether their pieces are symmetric or wrongly oriented in game).

## Do
1. Before: shots of a DS2 area with a clearly oriented PLNR object (e.g. a throne, lamp or tree) and of a DS2 item icon in the built game, to confirm the bug in the port, not only in dumps.
2. `dsimg`: one entry point that returns an upright frame by encoding and tag (RLE flipped except TILE/WALL; PLNR/PLAN as decoded). `decode_object` flips RLE only. Document the rule in `.okf/reference/dark-sun-data-formats.md` (replace "RLE rows are stored bottom-up").
3. Remove the per-tool flips that the rule now covers (loadui, startui, cinematics' DS2_FLIPPED and CMAT flip, uimix*, portraits), keeping each output unchanged where it was right: diff the DS1 build's override files before/after; only images that were wrong may change.
4. `dump_assets.py` uses the upright decode; re-dump `extract/ds1`, `extract/ds2`, `extract/dso` images (and `region.py all --objects` renders of DSO).
5. Rebuild DS1 and DS2, run the suites; after-shots of step 1.

## Done when
DS2 objects, item icons and the Lord Warrior pages are upright in the built game (shots), the DS1 build's images are byte-identical except ones shown wrong before, the dumps are upright, and the suites pass.

## Result (2026-12-08)
`dsimg.upright` / `decode_upright` / `decode_all_upright(chunk, tag)`: an RLE frame is flipped unless its chunk is TILE or WALL; PLNR/PLAN frames are kept as decoded; `decode_object` follows the same rule. loadui, startui, cinematics (`DS2_FLIPPED` removed), portraits, uimixui, uimix_mockups, dialogui, storeui and dump_assets now use it. dialogui's DS1 panel row (142 -> 0) and bone-frame rims were mirrored to match. Stage A before/after:
- DS1: 47 of 5760 files changed, all UI art made from RLE RESOURCE BMPs (dialog/store/UI-mix stone panels, paper and bone frames, buttons), which had been drawn upside down. The panels are now lit from the top, and DSBONE/DSPAPI/DSSCROL are exact vertical flips. Objects, creatures, portraits and areas did not change.
- DS2: 934 of 7245 changed:
  - 820 BAMs (items, creatures, objects, buttons): 754 are exact flips of main's frame 0, 49 are exact once cropped to the 32x32 icon cell, and 17 were downscaled icons.
  - The Lord Warrior text pages D2T/D2U 11101-11138, which now read correctly.
  - 15 areas' backgrounds and minimaps, plus the door boxes in 3 area YAMLs.
- Hidden-desktop shots of DS2 D2RG32 show the party upright, and the inventory shows potion DI03078 (DIB2928) upright.
- Re-dumped extract/ds1, ds2 and dso images (0 failures), and re-rendered the 90 DSO `--objects` maps (rgn0f is now upright).
- Gates: DS1 14/14, DS2 12/12.
