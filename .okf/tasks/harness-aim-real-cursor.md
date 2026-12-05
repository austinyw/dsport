---
type: task
title: 'Harness: map clicks failed on main for ~40 min (aim: view, SDL mouse garbage off the corner); cause unknown'
description: 'On 2026-12-05 ~14:30-15:10 every aimed map click missed on main too; SDL''s hidden-desktop mouse garbage sat 390 px off the centre. It cleared by itself. Find what makes the garbage move, or make clicks independent of it.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/harness.py]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T15:40:00Z
---

# Harness: map clicks failed on main for ~40 min; cause unknown

**Opened (agent, 2026-12-05):** found while merging pc-voice-female-import and ds2-request-codes-real-scenario.

## What happened
- About 14:30-15:10 on 2026-12-05, 19 DS1 and 5 DS2 map-click scenarios failed with "dialog did not start", on main too (`click_look`, `ds2_travel`), though main's 12:39 baseline passed them and nothing relevant changed. `start_menu` (a GUI press) passed.
- Failing `click` events: `aim: view`, `raw: [2622, 3549]` for `est: [3012, 3939]` (the game's mouse point 390 px up-left of the centre, the same in three runs). Passing runs: `aim: mouse`, `raw == est`.
- **Not the user's cursor** (first guess, disproved): a pass with the cursor at (0, 0) at ~15:30 looked like proof, but at 16:30 main passed with the cursor back at the same (3934, 748) that failed. Whatever moved SDL's garbage cleared by itself.
- `tools/sdl_hidden_probe.py` with the shipped SDL2.dll: GetCursorPos fails on the hidden desktop (err 5) and SDL's WM_MOUSELEAVE motion uses an uninitialised POINT (the probe's window: bottom-right corner). In GemRB that leftover normally lands on the centre (harmless), sometimes on the top left (`aim: topleft` copes); in that window it sat elsewhere and `aim: view` missed.

## Ideas (untested)
- `post_click` holds map clicks 100 ms between down and up (`hold` 0.1), so the leave's garbage motion can land between them and the up goes to the garbage point; GUI presses already use `hold: 0` for that reason. A no-hold map click passed once, but the failure could not be reproduced then, so it proves nothing.
- Log, on every `fail` of a click step, the SDL mouse point before and after the click, so the next occurrence says whether aim or the click itself missed.

## Done when
- The next occurrence is explained from logged data, and a change (with a scenario that forces that garbage, like `harness_aim_topleft` does for the top left) keeps map clicks working through it.
