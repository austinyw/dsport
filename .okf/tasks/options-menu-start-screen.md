---
type: task
title: 'Options on the start menu'
description: 'The display options (fullscreen, interface scale) reachable from the start menu too, not only from the Esc menu in a game.'
status: draft
task_state: done
verify: [start_menu_options, start_menu, options_display]
parent: options-menu-display
priority: 4
size: S
depends_on: [/tasks/options-menu-display.md]
touches: [gemrb/GUIScripts/darksun/Start.py, tools/startui.py]
tags: [ui, options, display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Options on the start menu

Follow-up of [options-menu-display](/tasks/options-menu-display.md), which put Options into the Esc menu only (`DSPauseMenu.ShowOptions`, settings logic in `DSOptions.py`).

## Context
- The start menu (`Start.py`, `start.chu` window 0) has four stone buttons carrying DS1's own lettering as art (made by `tools/startui.py`), not text. An Options entry there needs a fifth button with matching lettering (or a text button that fits the style) and room on the title card.
- `DSOptions` holds the logic (cfg path, fullscreen, heights); a start-menu view can reuse it as the Esc menu's Options view does.

## Do
- An OPTIONS button on the start menu opening the same display settings (fullscreen, scale).
- Extend `options_display` or add a menu scenario (`menu_steps`) that presses it.

## Done when
The start menu offers Options, its settings are stored as from the Esc menu, and the scenario passes with all others.

## Result (2026-12-10)
- **UI:** DS1's menu has no options entry (no lettering art to match), so the start menu gets a DSSTBTN stone text button "Options" (control 8, `tools/startui.py` `OPTIONS`, 668,560) at the bottom right beside EXIT TO DOS; `start.chu` regenerated (13 controls). It turns the start window into a Display view built from the picker controls: title "Display", lines "Mode: window|full screen", "Scale: <height>", and the note ("Smaller scale, bigger interface" / "Scale N at next start" / "Cannot store settings"); buttons Mode (4), Scale (6), Back (7). The values sit on the lines because "MODE: WINDOW" wrapped and clipped in the 117 px button (first shot).
- **Logic:** `Start.ShowOptions` / `ToggleFullScreen` / `NextScale` call the same `DSOptions` functions as `DSPauseMenu`, so the cfg written is the same.
- **Scenario** `start_menu_options` (menu_steps): Options, Mode to fullscreen (cfg `Fullscreen=1`, variable 1), back by the handler (clicks cannot reach a fullscreen window), Scale (cfg Height = next of `Heights()`, Width = `WidthFor`, note "next start"), Back, Start game, Begin. PASS (17 s); `start_menu` and `options_display` PASS too.
- **Gates on 061f0d20:** `harness.py --prove start_menu_options` OK (main's game FAIL: press failed, this build PASS); `--gate` DS1 16/16, `--gate --ds2` 12/12 (DS2 shares Start.py and start.chu).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED task-state options-menu-start-screen options-menu-start-screen: merge refused (nothing merged): task options-menu-start-screen: task_state is 'in-progress' on the branch; it must not reach main as that. Set `task_state: done` and add a Result line (or needs-user / open with the reason), commit in the worktree, then finish again.
