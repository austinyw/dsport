---
type: task
title: 'Harness aim: the user''s real cursor position breaks map clicks'
description: 'SDL''s WM_MOUSELEAVE garbage on the hidden desktop follows the real Windows cursor: with the cursor at (3934, 748) every centred map click aimed by the view estimate (aim: view) and missed; at (0, 0) it aims by the mouse and passes. Make Aim independent of where the user''s mouse is.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
tags: [harness, suite-fix]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T15:40:00Z
---

# Harness aim: the user's real cursor position breaks map clicks

**Opened (agent, 2026-12-05):** found while merging pc-voice-female-import and ds2-request-codes-real-scenario.

## Context
- From about 14:30 on 2026-12-05, 19 DS1 and 5 DS2 click scenarios failed with "dialog did not start", on main too (`click_look`, `ds2_travel`), although main's 12:39 baseline passed them and nothing relevant changed.
- `click` events of the failing runs: `aim: view`, `raw: [2622, 3549]` for `est: [3012, 3939]` (the mouse point 390 px up-left of the centre, the same in every run). Passing runs: `aim: mouse`, `raw == est`.
- Proof: with the user's cursor resting at (3934, 748) `click_look` fails every time; with the cursor at (0, 0) it passes (`aim: mouse`). So the `WM_MOUSELEAVE` garbage ([harness-aim-view-position](/tasks/harness-aim-view-position.md)) is the real cursor mapped into the hidden window, not always the client's top left, and the `view` fallback (estimate plus the learnt offset) misses the target.
- Single screen, 5120x1440 (`DISPLAY6`); a GOG-free detail, but the mapping depends on where the cursor sits.

## Approach (pick after measuring)
1. Log, for a few cursor positions, the raw mouse point against the cursor and the window's screen rect, to find the mapping SDL 2.0.22 uses (`GetCursorPos` + `ScreenToClient`?).
2. Fix `Aim` so a garbage point gives a right click anyway: e.g. the driver reports the cursor's client point at hover time so `Aim` can undo it, or the `view` path finds out why estimate + offset misses (the click lands on the centre while the view may not be centred). No engine change (GemRB is not ours).

## Done when
- `click_look`, `ds2_travel` and `harness_aim_topleft` pass with the user's cursor parked somewhere other than (0, 0) (for example the middle of the screen), and with it at (0, 0); a scenario or a driver test covers the non-corner garbage.
