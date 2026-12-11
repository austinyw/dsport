---
type: task
title: 'UI mix: BG2 hotkeys for every window and action'
description: 'Bind BG2s default keys (inventory I, map M, journal J, record R, spells, rest, quick slots, pause space) to the new UI and list them in the options.'
status: draft
task_state: done
verify: [ui_hotkeys]
priority: 5
size: S
depends_on: [/tasks/ui-menu-buttons.md, /tasks/ui-action-bar.md]
touches: [gemrb/GUIScripts/darksun/DSHotkeys.py, gemrb/override/keymap.2da, tests/scenarios/ui_hotkeys.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: BG2 hotkeys for every window and action

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Do
- Keys through GemRB's keymap (`keymap.2da`) or the darksun GUIScripts; one list of keys shown in the options or a help screen.
- Scenario: each window key opens its window (key steps).

## Done when
Every window and the main actions have a key, the list is shown in game, and the scenario passes.

## Result (2026-12-11)
Done. `darksun/DSHotkeys.py` + `override/keymap.ini` / `keymap.2da`: I inventory, C record (BG2's R stays walk/jog), J journal (no-op until DSJournal exists), M map, W / P spellbook on the preserver / priest book (again closes), S psionics and special abilities, O game menu, Z rest, K the key list; F1-F10 press the action bar's ten buttons (global hotkeys: KeyMap skips F keys); Space, 1-6, Esc stay the engine's. The list shows in a modal stone window (K, or the options panel's new row 5 "Keys": LIST). DSSpellbook and DSRecord now pass keymap keys to GameControl, so W/P/C work while they are open. Harness `key` steps know a-z and F1-F10. Scenario `ui_hotkeys` PASS 13/13 (dummy video and `--video hidden`; shot checked: two aligned columns, 25 keys). Notes in [ui-mix](/ideas/ui-mix.md) "Keys". Options panel: rows 3-4 stay free, so of the three planned rows (sound, music, walk/jog) one needs a second page or the Keys row moved. Follow-up: [hotkeys-in-stock-windows](/tasks/hotkeys-in-stock-windows.md) (map/inventory windows still take the keys).
