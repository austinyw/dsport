---
type: task
title: 'Harness: run window-free scenarios on SDL''s dummy video driver (no window, no GPU)'
description: 'A probe (2026-12-05) ran 55 DS1 scenarios on a no-OpenGL GemRB with SDL_VIDEODRIVER=dummy: 55/55 pass, 9% less time, no window at all. Make it a harness mode, used automatically for scenarios that send no window input, so each run costs less and more workers fit.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/harness.py, tools/gemrb_build.py, tools/paths.py, tools/build_game.py]
tags: [harness, performance, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T01:15:00Z
---

# Harness: dummy video driver for window-free scenarios

## Goal
Scenarios that need no game window run with no window at all (no hidden desktop, no GPU), so a GemRB run costs less and the machine-wide slot cap can carry more workers. User decision (2026-12-05): "9% isn't nothing, and it is using less of my computer's power, which means we can run more workers together."

## What the probe showed (2026-12-05, interactive session, not committed)
- Build: `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship <name> -DOPENGL_BACKEND=None` (the `-D` comes after the script's own `-DOPENGL_BACKEND=OpenGL` and wins; CMakeCache showed `None`).
- Run env: `SDL_VIDEODRIVER=dummy` **and** `SDL_RENDER_DRIVER=software`. Without the second, `SDL20VideoDriver::CreateSDLDisplay` asks for `SDL_RENDERER_ACCELERATED`, the dummy driver has only the software renderer, `SDL_CreateRenderer` fails ("Parameter 'renderer' is invalid") and GemRB then crashes (0xC0000005). With the OpenGL build the window itself fails ("OpenGL support is either not configured ... (dummy)"). Only warning left: `[SDL 2/WARN]: Unable to fetch refresh rate.`
- The game cfg names the GemRB folder (`GemRBPath`, `PluginsPath` from `build_game.py b` with `DS_GEMRB`): a run must load the no-OpenGL build's own plugins, or it gets the OpenGL video plugin.
- 55 DS1 scenarios (`-j4 --retry 0`, the 47 with no click/key/type/hover/shot step plus 8 shot-only ones), under a full worker load: **55/55 pass** on both. Sum of per-scenario times: hidden desktop 888 s, dummy 809 s (**-9%**); biggest gains merchant_store 23 -> 14 s, journal_teaquetzl 18 -> 12 s. A `shot` step only adds a "driver: no game window" note; it does not fail the run (a `shots_differ` expect would).
- Not measured: CPU and GPU per instance (the point of the change), and whether more slots fit.

## Approach
1. A second GemRB install from the ship tree with `-DOPENGL_BACKEND=None` (e.g. `gemrb-build\ship-nogl-install`, built by `gemrb_build.py` beside `ship-install`; paths.py names it). Keep it in step with `ship-install` (same source commit; the build stamp should cover it).
2. `harness.py`: a scenario whose steps send no window input (no `click`, `key`, `type`, `hover`, `press`, `shot` that an expect needs, no `shots_differ`, not `--manual` / `--foreground` / `--keep-open`) runs on the no-OpenGL install with both SDL env vars and its own `GemRBPath` / `PluginsPath` in the per-run `harness.cfg` (not a second game build). Others stay on the hidden desktop. A flag forces either mode. Report which mode ran.
3. **Keep the fps cap.** The hidden desktop needed `CapFPS=30` (`HIDDEN_FPS`, [paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md)) because GemRB's default VSync rendered at 144 fps. The dummy driver has no refresh rate to VSync to, so without the cap a software-rendered GemRB could spin unbounded: make sure the dummy runs get `CapFPS` too, and check the frame rate in one run.
4. Measure CPU (and GPU 3D) per instance, hidden vs dummy: the same scenario in both modes side by side, so other workers' load hits both alike (a worker can do this; absolute numbers for the slot cap need a quiet machine), and feed it to [harness-slots-recalibrate-fps](/tasks/harness-slots-recalibrate-fps.md) (the slot cap may rise).

## Done when
`harness.py --all` runs the window-free scenarios on the dummy driver by default and the rest as today, the full DS1 and DS2 suites pass, and the task records CPU/GPU per instance for both modes.

## Follow-ups
- [harness-input-in-game](/tasks/harness-input-in-game.md): the 80 scenarios with clicks/keys need a window today; moving input into DSHarness lets them use this mode too.
- [gemrb-library-logic-runner](/tasks/gemrb-library-logic-runner.md): the speed gain beyond 9% needs game time faster than real time.
