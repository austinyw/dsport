---
type: reference
title: "DS2 screen captures (GOG, DOSBox)"
description: "What the user's DOSBox captures of the original DS2 (Wake of the Ravager) show: default party, inventory, VIEW CHARACTER, USE, stores, dialog, and the paper and bone window frames the user wants reused."
status: draft
tags: [reference, captures, ds2, ui]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# DS2 screen captures (GOG, DOSBox)

Taken like the [DS1 captures](/reference/ds1-captures.md): Ctrl+F5 in the GOG copy's DOSBox window (`E:\games\Dark Sun 2\capture\dsun_NNN.png`), 320x200, palette mode with the live VGA palette.

## Set of 2026-12-04
Copied to `ref/captures/ds2-gog-2026-12-04/` (main checkout, not committed). 000 is from 2026-12-02 (a later, played game); 001-022 are one new game started with an empty party.

| File | Shows |
|---|---|
| 000 | Store, selling: inventory of Fromere (half-giant) with the merchant panel on the right: portrait, six wares with prices (24, 1200, 8, 400, 600, 16000), MORE / SELL. Hover text "METAL CHAIN ARMOR", party gold 5,000. HP readouts of three PCs are garbage (29965/61, -171/57, -129/62) |
| 001, 002 | SSI logo; "An official Advanced Dungeons & Dragons 2nd Edition computer product" notice |
| 003 | Start menu on a stone slab with a flame strip: START GAME / CREATE CHARACTERS / LOAD SAVED GAME / EXIT TO DOS |
| 004 | Intro picture: the dragon's head over a clawed hand holding the sun |
| 005 | Start of play: one PC in the street between two houses (rug, table with pots), sun-dial icon top left |
| 006 | Opening fight in the street: combat turn box top right ("Draxan ???/??? Okay Move : 4"), hourglass cursor over the acting figure, a scroll and a dropped item on the ground |
| 007-010 | VIEW CHARACTER of the default party: Ar'anda, Terrannus, Thy'rokh, Gerakis (values below) |
| 011, 012 | Inventory, Gerakis: hover texts "SELECT THY'ROKH" (over a party portrait) and "OBSIDIAN DRAGONSBANE" (over an item) |
| 013-015 | Inventory of Thy'rokh, Terrannus, Ar'anda |
| 016 | USE screen: Terrannus, CLERIC / LEVEL 1, 12 spell icons and one more in the lower pane, "SELECT SPELL LEVEL" |
| 017 | After the fight: message bar across the top (empty portrait box on the left) "Each party member receives 10000 experience points!" |
| 018 | **Loot window, bone frame**: six item slots (3 x 2) inside a frame of lashed bones, opened over the bodies in the street |
| 019 | **Item pop-up, paper frame**: torn parchment sheet top right with the item icon, its name "Scroll", three action icons and a USE button |
| 020 | **Note, paper frame**: the scroll's text on a full-width parchment sheet with torn, burnt edges ("Bakula, You are to meet our contact at the caravan gate ... Matthias"), dark red text |
| 021 | Dialog: speaker portrait top left, his line on a stone bar across the top, "WHAT DO YOU SAY?" with five replies on a stone bar across the bottom, the play area between them |
| 022 | Store, selling to a second merchant (elf portrait): wares at 300, 250, 400, 45000, 15000, 25000; Ar'anda's inventory; HP of two PCs lower than at the start (49/64, 10/78) |

## Default party (007-015)
A new game started with an empty party gets these four, in this order (party slot 1-4). This answers [ds2-roster-dosbox-check](/tasks/ds2-roster-dosbox-check.md)'s open question for [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md).

| | Ar'anda | Terrannus | Thy'rokh | Gerakis |
|---|---|---|---|---|
| Race, sex | Elf, female | Human, male | Thri-kreen, female | Half-giant, male |
| Alignment | Chaotic Neutral | Lawful Good | True Neutral | Chaotic Good |
| Classes, levels | Preserver/Psionic/Thief 6/6/7 | Cleric 7 | Fighter/Druid 6/6 | Gladiator 7 |
| STR DEX CON INT WIS CHR | 18 21 17 18 18 18 | 19 17 18 12 19 18 | 19 21 19 16 19 15 | 24 15 22 13 15 14 |
| EXP (next) | 40000 (55000) | 55000 (110000) | 32000 (35000) | 75000 (150000) |
| HP | 48/48 | 64/64 | 47/72 | 165/165 |
| PSI | 96/96 | 31/31 | 33/33 | 27/27 |
| AC | 4 | 2 | 0 | 5 |
| DAM line | 1x1D4+4 | 1x1D8+8 | 1.5x2D4+8 | 2x1D8+16 |
| Weapons (inventory screen) | Sling 1D4-2, Dagger 1D4+3, +1 Longsword 1D8+5 | +1 Longsword 1D8+8 | +1 Chatchka 1D6+3, +1 Gythka 1.5x2D4+8 (1D4+8) | +4 Dragonsbane 2x1D8+16, +1 Longsword 2x1D8+13 |

- Thy'rokh is hurt (47 of 72): these shots follow the opening fight (006), and the new game itself starts her at 72 (CHARSAVE; [data formats](/reference/dark-sun-data-formats.md) "DS2 new-game state"). Her "Druid" and its level are drawn in red, Terrannus's "Cleric 7" in a dim brown; the other class lines are yellow. What the colours mean is not known.
- Party gold: 5,000 (set by DSUN.EXE's START GAME handler, file 0x812FF).
- Each PC has a full-figure picture on the inventory's paper sheet and a small standing figure as the party-list portrait (not a face portrait). The inventory picture is RESOURCE.GFF `BMP ` 20000-20013 (76x106, PAL 1000, paper background included), one per race and sex in the OJFF 300-313 order (human M, F, dwarf M, F, elf M, F, half-elf M, F, half-giant M, F, halfling M, F, mul M, thri-kreen); Gerakis in 012 = 20008 (ds2-pc-figure-portraits, 2026-12-06).

## Window frames (user preference, 2026-12-04)
DS2 draws its windows in three materials:
- **Stone** (grey slab, spiked corners, flame strip on top): start menu, VIEW CHARACTER, USE, inventory, the dialog bars, message bar, combat turn box.
- **Paper** (cream parchment with torn, burnt edges, dark red text): notes (020), the item pop-up (019), and the sheet behind the figure in the inventory (011-015).
- **Bone** (lashed bones around grey slots): the loot window (018).

**The art** (RESOURCE.GFF, palette PAL 1000, index 0 transparent; found 2026-12-04, task ui-ds2-frame-art):

| BMP | Size | What | DS1 | DS2 |
|---|---|---|---|---|
| 15000 | 111x87 | paper with a rule and a button box: the item pop-up (019) | yes | yes |
| 15001 | 110x67 | plain paper sheet (the source of the paper pieces) | yes | yes |
| 15002 | 145x87 | wider plain paper sheet | yes | yes |
| 17000 | 189x117 | rolled scroll with knobs (not the decree of DS1 capture 005: that is CINE.GFF BMA 9, ds1-decree-scroll) | yes | yes |
| 12001 | 320x200 | full-width torn note sheet (020), opaque box 292x175 at (14,12) | no | yes |
| 13008 | 137x85 | lashed bones round grey with a 3 x 2 slot grid: the loot window (018) | yes | yes |

DS1's paper is pinker (its PAL 1000), and its bone frame is drawn differently from DS2's (bars stick out top left and bottom right instead of top right and bottom left; slots at other rows).

`tools/dialogui.py` `frames()` writes them with the dialog panel (Stage A, both games), scaled 3x nearest neighbour like the panel: nine pieces `DSPAP<p>` (paper, from 15001, 12 px rims) and `DSBON<p>` (bone, from 13008, per-game rims kept clear of the slots; the left/right edges are a clean stretch of pole, the fill the grey left of the first slot), `<p>` = TL T TR L C R BL B BR; and whole images `DSBONE` (13008), `DSPAPI` (15000), `DSSCROL` (17000), `DSNOTE` (12001, DS2 only). `dialogui.assemble(pieces, w, h)` builds a window of any size from the pieces. Limits: the bone bars slant, so a tiled top or bottom bar shows a small step at each tile join; DS1's bone fill is mottled and repeats visibly over large areas.

**The loot window** (task [loot-window-bone-frame](/tasks/loot-window-bone-frame.md), 2026-12-12): GemRB's container window (shared `Container.py`, GUIW window 8) already shows the pile in a 3 x 2 grid, the bone frame's own grid. `dialogui.loot_window` writes `DSLOOT` (Stage A, both games): DSBONE for the pile and, 12 px to its right, a second copy for the PC's backpack half (GemRB's window has one, DS2's does not: without it nothing can be dropped into a pile), its third slot column covered with the grey fill for the backpack scroll bar, gold, encumbrance and Done. `DSLoot.py` (a DSUIMix UI module) wraps `Container.OpenContainerWindow` / `UpdateContainerWindow`: moves the stock controls onto the slots (per-game slot positions `dialogui.LOOT_SLOTS`, measured on DSBONE; DS1's is the 3D render), hides the container icon, shows a scroll bar only when its list overflows, and aliases the window `WIN_LOOT`. A frame tiled wider from the DSBON pieces showed steps and seams at every join, so the backpack half reuses the whole frame. Scenarios `loot_bone_frame`, `ds2_loot_bone_frame`. With a pile of 7+ and a backpack of 5+ both bars show (inside the frames) and scroll a row at a time; DSLoot swaps the CHU's gold bars for DS stone ones (`DSUIMix.SCROLLBAR`, DSSCRL, 20 px, as the store and DS text areas) under the same ids 52/53, so `Container.py`'s `GetControl` / `SetVarAssoc` / `OnChange` keep working (task [loot-window-ds-scrollbar](/tasks/loot-window-ds-scrollbar.md)); DSLoot also hides the demo's backpack icon (control 54), which lay over the pile frame's top bar (task [loot-window-overflow-scroll](/tasks/loot-window-overflow-scroll.md); scenarios `loot_overflow_scroll`, `ds2_loot_overflow_scroll`).

**Notes** (task [note-window-paper-frame](/tasks/note-window-paper-frame.md), 2026-12-12): a DS2 item's USE handler (`CREATE_USE_TRIGGER(addr, chunk, name(-oid))`, most in MAS 99) shows a note by printing `"BOOK"` (switches to the sheet), then the text as `PRINT_STRING(98, ...)` / `PRINT_NEWLINE`, ending the page with `PRINT_STRING(115, gstr[2|3])`. DS1 prints no BOOK: it has no notes. Before this task the port showed no note at all (GemRB runs no script when an inventory item is used). `tools/notes.py` (Stage A, DS2) reads the literal BOOK pages of 11 items (30006, 30026, 30027 Matthias' orders, 30043, 30052, 30058-30060, 30063, 30064, 30067) into `override/dsnotes.2da` (ITM resref -> strref, pages joined by a blank line); `DSNote.py` (a DSUIMix UI module, window `WIN_NOTE` 87) wraps `InventoryCommon.UpdateItemDisplay` so the item info window's right button (control 9) reads **Read** for those items and opens the note on DSNOTE (876x525) in DS2's ink (113,12,0). Pages built by a CALL_LOCAL / COMPARE and the handlers' other effects are not taken ([ds2-item-use-handlers](/tasks/ds2-item-use-handlers.md)). Scenario `ds2_note_paper_frame`.

**The item pop-up** (task [item-info-paper-frame](/tasks/item-info-paper-frame.md), 2026-12-12): the port's item pop-up is GemRB's item info window (demo GUIINV.chu window 5, 513x481: title, name, icons, description text area 5 with scroll bar 6, buttons 8 / 4 / 9). `dialogui.frames` also writes `DSITEMI` (Stage A, both games), a paper sheet that size assembled from the DSPAP pieces; `DSItemInfo.py` (a DSUIMix UI module, before DSNote: both wrap `InventoryCommon.UpdateItemDisplay`) sets it as the window's background before the stock code fills the window, colours the labels and the description in DS2's ink (113,12,0) and moves the text area and its scroll bar inside the paper's 36 px rims. The window keeps GemRB's layout and buttons, not DS2's small 111x87 pop-up (DSPAPI): the description needs the room. Scenarios `item_info_paper`, `ds2_item_info_paper`.

**The inventory's paper sheet** (task [inventory-paper-sheet](/tasks/inventory-paper-sheet.md), 2026-12-17): the demo inventory window (GUIINV.chu window 2, 800x600; beige, not stone) draws a dark square with a circle round the paper doll at (305,71) 188x199; the paper doll button (control 50) is a 126x160 box inside it. `dialogui.frames` also writes `DSINVPAP` (Stage A, both games), a sheet that size from the DSPAP pieces (`INV_PAPER_FRAME`); darksun `GUIINV.SetPaperSheet` (after `CreateLegsSlot`, which places the legs slot by the stock frame) grows button 50 to the square and sets the sheet as its background, drawn under the doll animation, and moves it to the back of the window (`Window.AddSubview (Button)`: a created control such as the legs slot sits at the back, so the grown sheet hid it). Only on an 800x600 window. Scenarios `inventory_paper_sheet`, `ds2_inventory_paper_sheet`.

The user likes the paper frame for notes and the bone frame for looting. They may not map one to one onto GemRB's windows, but should be used where they fit: [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md) extracts the art, [loot-window-bone-frame](/tasks/loot-window-bone-frame.md) and [note-window-paper-frame](/tasks/note-window-paper-frame.md) use it.
