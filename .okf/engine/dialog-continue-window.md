---
type: architecture
title: "Dialog continue window"
description: "DSDialogUI lays the message window out as a Dark Sun stone panel (taller while a dialog is open) and re-anchors the continue/end window inside it on every open."
status: draft
tags: [dialog, ui, guiscripts]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-3f8fc60839623bd540c175062f83baf27e7c63e2
    resource: git:3f8fc60839623bd540c175062f83baf27e7c63e2
    last_modified: 2026-11-23T18:43:43Z
---

# Dialog continue window

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/guiscript.md`, `D:/Downloads/gemrb/gemrb/.okf/subsystems/gui-views.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/GUIScripts/MessageWindow.py`, `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/GUIScripts/GUICommonWindows.py` ([map](/engine/index.md#gemrb-side-map)).

`GUIWORLD.OpenDialogButton` placed the continue window once, from the message window's pre-dialog frame; at 1024x768 the window sat at y=768, off screen, and the dialog looked stuck. `gemrb/GUIScripts/darksun/DSDialogUI.py` wraps `OpenContinueMessageWindow` and `OpenEndMessageWindow` (which the core looks up by name on each use) so `_place()` sets the position from the MSGWIN frame before the original runs. `Game.EnterGame` installs it ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). This fixed the earlier prisoner-dialog bug.

## End button covered by the panel (task ultrawide-store-missing, 2026-12-01)
The stock `OpenContinueMessageWindow` focuses the continue window; `OpenEndMessageWindow` does not. `NextDialogState` (run when a reply is picked) focuses MSGWIN, and our button sits inside that panel, so on a dialog's last text page reached through a reply the panel was drawn over the "End dialog" button: the player saw no button and the dialog looked stuck (found by the user at Jark's "Please browse...", so the store never opened; any screen size). `DSDialogUI._front` now focuses the continue window after `OpenEndMessageWindow`. A click at the button's place worked even while it was covered, and the harness's `continue` step calls the handler, so only a picture shows this: `store_window` checks it with `continue_shown` ([Scenario format](/testing/scenario-format.md)) and then ends the page by a real click (`"continue": "mouse"`).

## Button label
The stock `OpenContinueMessageWindow`/`OpenEndMessageWindow` label the button with strrefs 9372/9371 (66/67 only when the game type is the GemRB demo). Those were empty TLK padding entries, so the button had no label. `build_game.py` now writes the demo's texts into them (9371 = 67 "End dialog", 9372 = 66 "Continue"): a data fix, no script change. Shown by `click_look`'s `statue_look` and `statue_end` shots.

## Dark Sun look (task dialog-window-look, 2026-11-27)
Dark Sun's dialog window is WIND/BMP 3007 (RESOURCE.GFF, PAL 1000): a 320x58 stone panel with a dark bevelled rim (rows 142-199 of the 320x200 bitmap, index 0 transparent). The original shows it twice: speaker portrait and words at the top of the screen, "WHAT DO YOU SAY?" (yellow 231,235,24) and the replies at the bottom; speaker text and replies are orange (255,166,0). Reference: `dsun_dialogue.png` (user's capture, not committed).

- `tools/dialogui.py` (run by `build_game.extract`) nine-slices the panel at scale 3 into `DSP<w>.png` (w x 156, message log) and `DSPD<w>.png` (w x 300, dialog open) for each width in `WIDTHS` (1024, 1280, 1366, 1600, 1920, 2560). GemRB blits a window background unscaled, so every size needs its own image: DSDialogUI takes the widest panel that fits the screen and centres the window (task widescreen; at 1280x720 and 1920x1080 the panel spans the screen). Everything else (store, inventory, Esc menu, start) is loaded `WINDOW_CENTER` (LoadWindow's default) and needs nothing for 16:9.
- `DSDialogUI.Install()` lays out the demo's GUIW window 0 again (full width, text area inside the rim, scrollbar and the demo's four buttons at the right) and wraps `GUIWORLD.DialogStarted`/`DialogEnded` to switch between the two sizes. The continue window's own background is cleared and its button sits inside the panel above the bottom rim.
- Colours: `gemrb/override/colors.2da` (GemRB's shared table) sets DIALOG to the DS orange; the TextArea's option colour is orange, hover and SELECTED yellow (SELECTED also colours the `1. - ` reply numbers, TextArea.cpp).
- Shown by `big_dialog`'s `cragg` shot (five replies, all visible; before, the 800x240 demo box cut the fifth off) and `click_look`'s `statue_look`.
- Replies already picked are dimmed (task [ds-dim-spoken-choices-enable](/tasks/ds-dim-spoken-choices-enable.md), 2026-12-12): GemRB's GUIEnhancements bit 128 (gemrb/gemrb#2675, on the ship GemRB, not in 0.9.5) is set in `darksun.ini` (191), and `colors.2da`'s `TA_LB_SPOKEN` 0xb4b4b4ff tints them to ~70%: DS orange (254,165,0) becomes (179,116,0), still readable. Without the row the tint is red. Scenario `dialog_spoken_reply_dim` (Hesutu's "Let's change the subject." loop) counts the pixels with the `shot_pixels` step.

What GemRB cannot do without engine changes (we ship a stock GemRB):
- Two panels: DialogHandler writes the speaker portrait (`TextArea::SetSpeakerPicture`, drawn at the TextArea's top left), the speaker's words and the replies into the one TextArea `MsgSys`, so text and replies cannot sit in separate windows.
- No "WHAT DO YOU SAY?" header: the replies follow the text directly.
- The speaker's name is printed before the text (`DisplayFormatName` "Name - text", hardcoded), in the actor's major colour; DS shows no name. Reply numbers `1. - ` are hardcoded too.
- The message window keeps its history (earlier lines scroll above); DS shows only the current page.
- The portrait is the speaker's own (its CRE SmallPortrait), read at every state; DS instead sets it per line with GPL `SHOW_PIC id` (PORT chunk id, dialog print command 1), and it stays until the next one (the scripts never clear it). The build gives each speaker one id as its own, as `D1PnnnL` (3x, matching the panel) ([Dialog speaker portraits](/tasks/dialog-speaker-portraits.md)), and the transition into a page with another face switches it ([Portrait switching](#portrait-switching-task-dialog-portrait-switch-2026-12-17)).
- What the panel shows is the dialog's **owner** (DialogHandler's target): its SmallPortrait (`CopyPortrait`; none = no picture) and its name (`DisplayStringName`; an empty name prints the text alone, no "Name -"). A script dialog used to be Player1 with itself, so it showed the PC's face and name. Since [Script dialog portraits](/tasks/script-dialog-portraits.md) it starts on a helper: `CreateCreatureObjectOffset("D1NAR<id>",Player1,[0.0])` then `ActionOverride(Player1,StartDialogOverride(<dlg>,"DSNAR<id>"))` (Player1 is the protagonist, so BeginDialog swaps nothing: Player1 picks the replies, the helper owns the text). D1NAR<id> (actors.write_narrators): no name, STATE_INVISIBLE, 1x1 empty sprite, off the search map, portrait `D1P<id>L`; `D1NAR000` (no portrait) for narration. Its script DSNARR destroys it once `NumTimesTalkedToGT(0)` and `ActionListEmpty()` (a dialog participant runs no script while the dialog is open, Scriptable::ExecuteScript), or after an hour if never talked to. The owner runs the dialog's bare actions, so the translator's bare `Enemy()`/`Attack()`/`RunAwayFrom()` in script dialogs are wrapped in `ActionOverride(Player1,..)` to keep their old effect. Shown by `script_dialog_portrait` (shots `opening`: narration, `portrait_119`).
- The continue/end button (task dialog-continue-button-art, 2026-12-05): DS has no such button (it pages on a click or key), so it wears the game's stone button face (BMP 5016, DS2 19003, the store's Buy/Sell face): `dialogui.continue_button` nine-slices it at scale 2 to 196x44 into `DSDLGBTN.bam` (frames up, pressed, disabled). `DSDialogUI._place` sets it with `SetSprites` and shrinks the demo's 279x50 button to that size around the same centre; the label (strrefs 9371/9372) stays. Shown by `click_look`'s `statue_look` and `statue_end`.

## Portrait switching (task dialog-portrait-switch, 2026-12-17)
No script action sets a portrait, but effect opcode 107 does (`Actor::SetPortrait`; param2 0 = the small portrait, which is the one the panel draws; `none` = no picture). `DialogHandler::DialogChoose` reads it after the chosen transition's actions were added, so only an action that runs at once (instant.ids, queue empty) changes the next page.

- **Action**: `SHOW_PIC(85)` becomes `ApplySpell("DSPIC085",Myself)` (`dsrc.portrait_action`; `DSPIC<id>.SPL` from `dlgportraits.write_spells`), run by the dialog's owner. `ApplySpell` by resref is action **414**, ours (`gen_ids.py`), and only 414 is in `instant.ids`: BG2's 160 (`ApplySpellRES`) stays a queued action everywhere. GemRB looks an action name up from the end of the table, so `ApplySpell(` finds 414.
- **With delayed actions**: a transition that also has queued actions is written as portrait, `BreakInstants()`, the rest, and compiled `IE_DLG_IMMEDIATE` (`dsrc.starts_immediate`): the portrait runs at once, the rest waits exactly as GemRB makes it wait without the flag.
- **Pass** (`tools/translate/dlgportraits.py`, after every dialog is built): keeps only the changes that change what shows and sets the owner's own portrait back where the dialog ends on another. It follows (own, shown) pairs through the states, since several speakers share a dialog; their `Name("DS<oid>",Myself)` first-page triggers tell them apart. A script dialog's helper (D1NAR<id>) leaves with the dialog, so it is not set back.
- **First page**: no action runs before it, so it always shows the owner's own portrait. `default_pic` therefore picks the id DS shows on the first pages that speaker can open, then the one shown most.
- **Limits**: the name before the text stays the owner's ("Tanelyv - " on the Blind One's line). A speaker whose first pages show different faces gets the most common. An end that speakers with different portraits reach keeps the last face (the build line "ends that keep the last one"; DS1: the statues' G0570001; DS2: G1750001, G27001CE).
- **Size budget** (2026-12-18): portrait actions keep states and paths from merging, so a big dialog can go over the size budget. `driver.build_tries()` (one retry loop for serial and worker builds) then rebuilds it without them (`DialogBuilder.pic_actions = False`) before it gives up any other precision. Those dialogs show the owner's face throughout; the build line "dialogs too big with portrait actions" names them (2026-12-18: 22 in DS1, 128 in DS2; task dialog-portraits-big-dialogs).
- Shown by `dialog_portrait_switch` (Tanelyv 120, Blind One 84/85, 120 again) and `dialog_portrait_restore` (44, 32, 83, end; the next talk starts with 44).
