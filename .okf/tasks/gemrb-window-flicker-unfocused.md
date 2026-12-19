---
type: task
title: 'GemRB window flickers black while another window has focus and the user types'
description: 'With the game alt-tabbed away, typing in another window makes the GemRB window flicker black.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/]
tags: [windows]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# GemRB window flickers black while another window has focus and the user types

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"while i have the game alt-tabbed, as i type, the gemrb window is flickering black."

## Do
- Find whether it is our setup (the cfg's video settings the installer writes: fullscreen vs windowed, renderer, vsync) or GemRB's own SDL2 handling of key events while unfocused (a redraw or clear on each event). Reproduce with a windowed GemRB that is not in the foreground, without putting a visible window on the user's screen (a test window behind others, or report the steps for the user).
- If it is GemRB's own bug and stock 0.9.6 shows it, it is an upstream matter ((memory: upstream port scope only): only if the port needs it); file it as proposed with the evidence rather than fixing it here.

## Done when
- The cause is named with evidence (which setting or code path), and either fixed in our config with a before/after, or filed upstream-side as a proposed task.
