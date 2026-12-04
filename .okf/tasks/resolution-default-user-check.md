---
type: task
title: 'User checks the desktop-derived play resolution in fullscreen'
description: 'The play cfg now gets the desktop aspect at height 768 (2730x768 on a 5120x1440 desktop); the user checks GUI size and map view in fullscreen and picks the height or Fullscreen default.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/installer-resolution-default.md]
touches: [tools/resolution.py, tools/build_game.py, tools/install.py, .okf/reference/gemrb-reference.md]
tags: [display, installer, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# User checks the desktop-derived play resolution in fullscreen

## Goal
The user confirms the default play resolution looks right on their monitor, or picks another height.

## Context
- [installer-resolution-default](/tasks/installer-resolution-default.md): `tools/resolution.py` picks height 768 (or less) at the desktop's aspect; on the user's 5120x1440 desktop the play cfg gets `Width=2730 Height=768`, `Fullscreen=0` unchanged. See [GemRB reference](/reference/gemrb-reference.md) "Default play resolution".
- Windowed at 2730x768 the window is small on a 5120x1440 desktop; SDL only enlarges it in fullscreen (Ctrl+F or `Fullscreen=1`).

## User decision (2026-12-03)
**Height 1080 and start fullscreen.** Set `HEIGHT = 1080` in `tools/resolution.py` (update its docstring and `--selftest`: 1920x1080 -> 1920x1080, 5120x1440 -> 3840x1080, ...) and write `Fullscreen=1` into the play cfg (`build_game.py`, the play cfg only: the test cfg stays windowed for the hidden-desktop harness), and update `install.py --res` help and the GemRB reference's "Default play resolution". The in-game way to change both is [options-menu-display](/tasks/options-menu-display.md).

## User answer (2026-12-03, partial)
The 900 and 1080 heights both look fine in fullscreen. Still open: which height becomes the default (`HEIGHT` in `tools/resolution.py`, now 768), and whether the play cfg defaults to `Fullscreen=1`.

## Questions for the user
1. In fullscreen (Ctrl+F) at 2730x768, are the GUI and text a good size? Is the area view enough (wheel zoom-out gives more map)?
2. Keep height 768, or use another (e.g. 900, 1080)? One constant: `HEIGHT` in `tools/resolution.py`.
3. Should the play cfg default to `Fullscreen=1`?

## Commands for the user (PowerShell, any window)
The default (2730x768), then Ctrl+F for fullscreen, Alt+F4 to close:
```
cd D:\Downloads\gemrb
& "D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe" -c "D:\Downloads\gemrb\dsport\build\darksun-ds1.cfg"
```
Other heights at the same 32:9 aspect (900 -> 3200x900, 1080 -> 3840x1080), as extra cfgs next to the real one:
```
cd D:\Downloads\gemrb
$cfg = "D:\Downloads\gemrb\dsport\build\darksun-ds1.cfg"
(Get-Content $cfg) -replace '^Width=.*','Width=3200' -replace '^Height=.*','Height=900' | Set-Content "D:\Downloads\gemrb\dsport\build\darksun-ds1-900.cfg"
(Get-Content $cfg) -replace '^Width=.*','Width=3840' -replace '^Height=.*','Height=1080' | Set-Content "D:\Downloads\gemrb\dsport\build\darksun-ds1-1080.cfg"
& "D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe" -c "D:\Downloads\gemrb\dsport\build\darksun-ds1-900.cfg"
& "D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe" -c "D:\Downloads\gemrb\dsport\build\darksun-ds1-1080.cfg"
```
The extra cfgs share the game's saves; delete them afterwards (`Remove-Item D:\Downloads\gemrb\dsport\build\darksun-ds1-900.cfg, D:\Downloads\gemrb\dsport\build\darksun-ds1-1080.cfg`).

## Done when
The user has answered; any change to `HEIGHT` or `Fullscreen` is made and the play cfg rebuilt.

## Result
Done: play cfg now 3840x1080 `Fullscreen=1` on the 5120x1440 desktop (height 1080 at the desktop aspect); test cfg unchanged.

## Outcome (2026-12-04)
- `tools/resolution.py`: `HEIGHT = 1080`; selftest now 1920x1080 -> 1920x1080, 2560x1440 -> 1920x1080, 5120x1440 -> 3840x1080, 3440x1440 -> 2580x1080, small desktops keep their own height (9 checks, ok).
- `tools/build_game.py`: `Fullscreen=1` in the play cfg only; the test cfg keeps `Fullscreen=0` (hidden-desktop harness).
- `install.py --res` help and the GemRB reference's "Default play resolution" updated.
- The worktree build regenerated the play cfg; main's `build/darksun-ds1.cfg` is rewritten by main's next build after the merge.

## Depends on
- [installer-resolution-default](/tasks/installer-resolution-default.md)
