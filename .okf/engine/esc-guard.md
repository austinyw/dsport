---
type: architecture
title: "Esc guard"
description: "DSEscGuard: a global Esc hotkey on GAMEWIN that prevents the engine assert after Esc."
status: draft
tags: [ui, crash, guiscripts]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-b46b2d5cb305b941a6084e5bb65e59fa6d906347
    resource: git:b46b2d5cb305b941a6084e5bb65e59fa6d906347
    last_modified: 2026-11-23T21:57:24Z
---

# Esc guard

With no view consuming Esc, GAMEWIN hides and the next mouse event trips an engine assert (seen twice in play tests). `DSEscGuard.py` installs a zero-size escape button on GAMEWIN after GameControl exists; it cancels target mode when no top window is open and lets Esc reach an open top window. Installed from `Game.EnterGame` after the dialog UI ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). Esc needed real scancodes in `run_capture.ps1` because SDL ignored posted keys without them ([Play-test harness](/testing/play-test-harness.md)). An Esc pause/menu is an open task ([Esc pauses and opens a menu](/tasks/esc-pause-menu.md)).
