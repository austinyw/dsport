---
type: idea
title: 'UI mixing the original and BG2'
description: 'The UI should look like a mix of the original and BG2: sidebars, action bar, hotkeys, etc.'
status: draft
idea_state: accepted
tasks: [/tasks/phase-4-rules-ui.md]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# UI mixing the original and BG2

The UI should look like a mix of the original and BG2: sidebars, action bar, hotkeys, etc.

## Layout mockups (task ui-mix-layout, 2026-12-06)
`tools/uimix_mockups.py [out dir]` draws three 1920x1080 in-game screens from DS1's own art; default output `build/ui-mix/` (copies in the main checkout's `build/ui-mix/`, not committed).

**Chosen (user, 2026-12-06): A, BG2 columns** ([ui-mix-layout-choice](/tasks/ui-mix-layout-choice.md)). The UI tasks below build to it: menu button column left, portrait column right, message log and action bar in a bottom panel.

What DS1 itself does (captures in [DS1 captures](/reference/ds1-captures.md), 007/020/022): no fixed UI at all. The area fills the 320x200 screen; a small stone menu button sits top left and opens the icon panel (BMP 10000 frame: party portraits, then the control icons); in combat a stone status box top right shows the active PC (name, class, status, moves left). Portraits with "HP/max Okay" lines appear only on the inventory screen (left column). BG2 instead keeps a menu column on the left, portraits on the right and the message log plus action bar along the bottom.

Shared pieces, all DS1 art at the port's scale (areas and the dialog panel are drawn at 3x): panels are the dialog panel (BMP 3007, nine-sliced, as `dialogui.nine_slice`); buttons are DS1 ICONs (10100-11105 carry their own stone frame; the 6001-6010 action icons and the 3044-3047 elemental sphere icons go in the 34x34 slot box ICON 11100); portraits are the GPLDATA PORT faces at 2x in the inventory's portrait frame (BMP 12000) with DS1's yellow "54/54 Okay" line; text is DS1's font at 2x. The icon meanings are read off the art and are a first guess for [ui-menu-buttons](/tasks/ui-menu-buttons.md) and [ui-action-bar](/tasks/ui-action-bar.md): menu = 10105 map, 11105 journal, 11102 inventory, 10100 record, 11103 spells, 11104 psionics, 10103 options, 10102 save; actions = 6001 select, 10111 look/talk, 6003 melee, 6005 missile, 3044-3047 quick spells, 10112 combat, 6010 wait. The red-crossed ICONs (6002, 6004, 6006, 6008, 6009) are DS1's "cannot" states of the same actions.

| Mockup | File | Play area left | Layout |
|---|---|---|---|
| A, BG2 columns | `ui-mix-a-bg2-columns.png` | 1650x850 | Menu column left (8 buttons), portrait column right, message log and a 2 x 5 action bar in a 230 px bottom panel. Closest to BG2; the most screen given to UI. |
| B, DS1 open screen | `ui-mix-b-ds1-open.png` | 1920x1080 (panels float) | DS1's menu button top left (opens the menu buttons, as DS1 does), floating portraits down the left, DS1's combat status box top right, a 3-line log bottom left and a one-row action bar beside it. Closest to DS1; the area shows between the panels. |
| C, bottom console | `ui-mix-c-bottom-console.png` | 1920x830 | One 250 px stone console (BG1/IWD style): 2 x 4 menu buttons, the log, a 2 x 5 action bar and the four portraits in a row. Full-width view, everything in one place. |

All three are built from GemRB windows the port already uses (the message window is the dialog panel today); none needs an engine change as far as the layout goes. The play area is the arena capture (dsun_022) at 3x: sand tiled, one fence band, one PC.

## Shared art and hooks (task art-ui-panels, 2026-12-07)
Each UI task adds only its own `DS<name>.py` (with an `Install()`) and scenario; the art and the hooks are shared:
- **Art** (`tools/uimixui.py`, Stage A of both games, built not committed): the stone panel as `DSUS<k>.png` window backgrounds (`BG_SIZES`: 400x1600 column, 3840x400 bar, 1024x768, 1600x1200, 3840x1600), the rim pieces `DSUSRR` (right), `DSUSRB` (bottom), `DSUSCBR` (corner); **every ICON as `DSI<id>.bam`**, 68x68, frames 0 up, 1 pressed, 2 selected (gold rim), 3 disabled (ICONs from 10000 carry their own stone frame; the rest sit in DS1's slot box 11100); the portrait frame `DSUPFRM.png` (BMP 12000 at 2x). DS2 has no 6001/6003/6005/6010 (the select, melee, missile and wait icons): check `DSUIMix.HasIcon`. Contact sheet: `uimixui.py --sheet <game dir> <pieces dir> <png>`.
- **Hooks** (`gemrb/GUIScripts/darksun/DSUIMix.py`): `Frame(win)` dresses a window of any size in the stone (call it before adding controls, or keep them 24 px clear of the right and bottom edges; call again after a resize); `Icon(btn, id)`; `HasIcon(id)`; `PORTRAIT_FRAME`. `Game.EnterGame` calls `DSUIMix.Install()`, which runs `Install()` of each module of `UI_MODULES` that exists (`DSPortraitColumn`, `DSMenuButtons`, `DSActionBar`, `DSJournal`, `DSMapWindow`, `DSRecord`, `DSSpellbook`). Scenario `ui_mix_art`.
- **Why runtime frames:** GemRB 0.9.5 neither scales nor tiles a picture; a view's background is blitted at its top-left, clipped to the view (`View.cpp:239-247`, `257-274`). So `Frame` sets the big background (cut by the window's edge) and three event-ignoring buttons whose own backgrounds are the right rim, the bottom rim and the corner, all cut from one nine-slice so the tiles line up.
- **Portrait column** (task ui-portrait-column, 2026-12-10): `darksun/DSPortraitColumn.py`, alias `PORTWIN` (so the engine's EF_PORTRAIT refresh runs; `Install` points `PortraitWindow.UpdatePortraitWindow` at its `Update`). 150 px wide at the right edge, `BOTTOM` 230 px left free; a slot is the face button (DS1 faces as their 2x `D1PnnnM`), the frame `DSUPFRM` on its own event-ignoring button on top (as the face button's background its transparent opening made `View::HitTest` miss the button), a 2 px gold selection rim and the yellow "HP/max Okay" line. Click selects, double click opens the inventory, the face reddens bottom-up with lost HP. Slots close up on short screens (720 px: no gap). Scenario `ui_portrait_column`. **DS2** (task ui-portrait-column-ds2, 2026-12-10): DS2's BMP 12000 is a different 73x73 frame (opening about 55x57) made for its 72x72 faces, which it overlaps on purpose; at 2x (146 px) it did not fit the column (126 px inside the rim) and was clipped to DS1's 96x94 slot. So `uimixui` writes DS1's frame at 2x and DS2's at 1x, and the slot takes `DSUIMix.PortraitFrameSize()` (DS2 = the game with `D2RG01.ARE`; scripts cannot read a picture's size). Either game's faces fit either frame: the frame on top hides the face's outer 4-9 px. Scenario `ds2_ui_portrait_column` (D2RG32).
- **Spellbook** (task ui-spellbook-windows, 2026-12-10): `darksun/DSSpellbook.py`, alias `WIN_SPELLBOOK`; `Install` puts the module into `sys.modules` as `GUIMG` and `GUIPR` (the generic ones need BG2's CHU windows; the demo pack's are empty), so `OpenMageWindow` / `OpenPriestWindow` / `OpenSpellBookWindow` open it. One 700x650 stone window, BG2 memorisation (kept, [ds-spell-known-casts](/tasks/ds-spell-known-casts.md)): Preserver / Priest book buttons and level buttons 1-9 (`DSSTBTN`), a row of memorised slots (one per slot of the level; a copy memorised since the last rest shows its icon's disabled frame; a free slot is DS1's empty box ICON 11100), the known spells below (click memorises, a click on a memorised copy unmemorises, right click shows the description in the info box), Done / Esc. Icons: spell `DSSP<n>` is `DSI<21000 + n - 1>` (ds1-default-party-powers-spells), else the SPL's own icon. While open it is the selection change handler, so a portrait click switches the PC.
  - **Spell slots**: GemRB sets a PC's slots only from GUIScripts (BG2 chargen and `LevelUp.py`: `SetMemorizableSpellsCount` from the `MXSPL*` tables), and neither DS chargen nor the pregens did, so no PC had a wizard slot. `DSSpellbook.SetupSlots` raises each PC's base slots to its classes' `clskills.2da` MAGESPELL / CLERICSPELL / DRUIDSPELL table row (`GetPlayerLevel(pc, ISMAGE...)`), never lowers them; `Install` runs it for the party, `Open` for the PC shown. A book counts as the PC's only when its classes give slots (`ClassSlots`): a pregen fighter reports priest slots of level 1 too (Gerakis 3). Scenario `ui_spellbook_windows` (party 6: Cilla memorises Grease by click, unmemorises, memorises, rests; the copy is ready and in `Spellbook.GetUsableMemorizedSpells`).
- **Map window** (task ui-map-window, 2026-12-10): `darksun/DSMapWindow.py` lays GUIMA's GUIMAP window out again in the stone: 728x712 (fits 720 px screens), centred left of the portrait column; yellow "Area Map" title, the map at its full 672x582 (`areasrc.fit_minimap`'s size), a Close button in `DSDLGBTN`; the WMAP toggle and the world-map placeholder (controls 1, 2) hidden, as Dark Sun has no world map. `Install` rebuilds `GUIMA.OpenMapWindow`/`ToggleMapWindow` (closures bound to the old init at import) and repoints MSGWIN's map button. No exit travel: GemRB's map control has none. **Resizing a CHU window smaller:** lay its controls out first, then `SetFrame` the window and `ScrollTo(0, 0)`; otherwise the content view scrolls by the shrink (`ScrollView::ContentView::SizeChanged`) and every control draws offset from its frame (54 px here) while `GetFrame` looks right. Scenario `ui_map_window`.
- **Character record** (task ui-record-window, 2026-12-10): `darksun/DSRecord.py`, alias `WIN_REC`, a 960x640 stone window built at runtime (the demo pack has no GUIREC). Left: name, race, classes and levels (class row order = IE_LEVEL..3, a kit names its class), alignment, XP, HP, AC, THAC0, abilities, the five 2e saves; right: proficiency stars, thief skills (thief classes), PSPs (`DSPsionics.GetPSP`) and known powers. Modified stats. Previous/Next select that PC (the record follows the selection), Close or Escape closes. `Install` sets `GUICommonWindows.OpenRecordsWindow = DSRecord.Toggle` for the menu button. `DSRecord.Lines(pc)` gives the texts. Scenario `ui_record_window` (pregen party 1, PC 3 against DSPG13's CRE). **DS2** (task ui-record-window-ds2, 2026-12-10): no table or name was missing; all four of DS2's default party show the original's VIEW CHARACTER values (`ds2-captures.md`, incl. Thy'rokh hurt at 47/72). Ar'Anda's 18 powers wrap to six lines, so the right column is spaced proficiencies 5 rows, thief skills 6, psionics 10 (ending above the buttons; before, Close covered the last line). Scenario `ui_record_window_ds2`.
- **Menu buttons** (task ui-menu-buttons, 2026-12-10): `darksun/DSMenuButtons.py`, alias `DSMENU`, a 120 px stone column at the left edge above the 230 px bottom panel (two buttons per row when 8 rows do not fit: 720 px screens). Buttons in BG2's order: map 10105 (`GUIMA.ToggleMapWindow`), journal 11105 (`DSJournal.Toggle`), inventory 11102 (`GUIINV.ToggleInventoryWindow`), record 10100 (`DSRecord.Toggle`), spells 11103 (`DSSpellbook.Toggle`), psionics 11104 (`DSActionBar.Abilities`), options 10103 (the game menu, `DSPauseMenu`), rest (`DSMenuButtons.Rest`: `GemRB.RestParty(15, -1, 0)`, not the stock `RestPress`, which crashes on the missing `pdialog.2da`, see gemrb-facts "Rest and journal"; on DS1 areas it refuses outside fire rings). DS1 has no rest ICON (checked every 10000-15109 ICON), so rest is the slot box 11100 with a "REST" label. The slot box is hollow and `Button::HitTest` misses clicks on a transparent pixel of the up frame, so the box is an event-ignoring button under a picture-less clickable one. A press first focuses an open `WIN_TOP` (map, inventory): `CreateTopWinLoader` does nothing while the open top window lacks the focus, and the press has just focused the column. Handlers are looked up at press time: a window module added later (`DSJournal.Toggle`, `DSSpellbook.Toggle`) needs no edit, and a button whose module is missing is disabled. Scenario `ui_menu_buttons`.
- **Limit:** DS2's stone (BMP 12003) shows a horizontal seam where its 126 px centre tile repeats, as its dialog window already does.

## Tasks
- [Phase 4: Dark Sun rules and UI](/tasks/phase-4-rules-ui.md)
- [ui-mix-layout](/tasks/ui-mix-layout.md)
- [ui-mix-layout-choice](/tasks/ui-mix-layout-choice.md)
- [ui-portrait-column](/tasks/ui-portrait-column.md)
- [ui-action-bar](/tasks/ui-action-bar.md)
- [ui-menu-buttons](/tasks/ui-menu-buttons.md)
- [ui-hotkeys](/tasks/ui-hotkeys.md)
- [ui-record-window](/tasks/ui-record-window.md)
- [ui-spellbook-windows](/tasks/ui-spellbook-windows.md)
- [ui-map-window](/tasks/ui-map-window.md)
- [ui-journal-window](/tasks/ui-journal-window.md)
- [art-ui-panels](/tasks/art-ui-panels.md)
