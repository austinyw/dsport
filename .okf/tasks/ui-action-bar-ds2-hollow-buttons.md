---
type: task
title: 'UI mix: DS2 action bar fallback buttons miss clicks on their hollow centre'
description: 'DSActionBar gives a DS2 button whose ICON is missing the hollow slot box (11100) as its sprite; Button::HitTest misses a click on a transparent pixel of the up frame, so a click on the middle of STOP, MELEE, MISSL or PAUSE probably does nothing in DS2.'
status: draft
task_state: done
parent: ui-menu-buttons
priority: 4
size: S
touches: [gemrb/GUIScripts/darksun/DSActionBar.py, gemrb/GUIScripts/darksun/DSUIMix.py, gemrb/GUIScripts/darksun/DSMenuButtons.py, tests/scenarios/ds2_ui_action_bar.json]
verify: [ds2_ui_action_bar, ui_action_bar, ui_menu_buttons]
tags: [ui, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:35:00Z
---

# UI mix: DS2 action bar fallback buttons miss clicks on their hollow centre

## Goal
Every DS2 action bar button reacts to a click anywhere on its face.

## Context
Found in [ui-menu-buttons](/tasks/ui-menu-buttons.md): its REST button (slot box 11100 with a label) never got a harness press until the box moved to an event-ignoring button under a picture-less clickable one. `Button::HitTest` (ship `core/GUI/Button.cpp:662-673`) returns `!Unpressed->IsPixelTransparent(p)` when the button has no picture. `DSActionBar.Open` uses the same slot box as the sprite of any button whose ICON the game lacks (DS2: 6001, 6003, 6005, 6010), so those buttons should have the same hole. Not yet seen in DS2: check first.

## Do
- In DS2, press STOP / MELEE / MISSL / PAUSE through the harness (`press`), and confirm the miss.
- If confirmed, give the fallback the DSMenuButtons fix (box on a `IE_GUI_VIEW_IGNORE_EVENTS` button, a `IE_GUI_BUTTON_NO_IMAGE` button with the label on top), or move it into a shared `DSUIMix` helper both use.

## Done when
A DS2 scenario presses each fallback button and sees its action; all scenarios pass.

## Result (2026-12-11)
Confirmed, then fixed. Unfixed, a real click at the centre of MELEE, MISSL and PAUSE in DS2 did nothing (new scenario `ds2_ui_action_bar`: steps 6, 10 and 12 failed; STOP's own check passed only because no target mode was left to clear). The fix is a shared `DSUIMix.LabelledBox(win, cid, box_cid, x, y, w, h, label)`: the slot box goes on an event-ignoring button `box_cid`, and a picture-less button `cid` on top carries the label and takes the clicks. It is used by DSMenuButtons' REST, by the four DS2 fallbacks of DSActionBar (boxes at MSGWIN ids 120-129; `Place` moves and hides both, `Update` disables both), and by the abilities chooser's icon-less psionic powers (the same hole, DS1 and DS2). `harness.py --ds2 --prove ds2_ui_action_bar`: main's game FAIL (expects 2/3), this build PASS.
