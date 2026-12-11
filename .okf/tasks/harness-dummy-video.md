---
type: task
title: 'Harness: run window-free scenarios on SDL''s dummy video driver (no window, no GPU)'
description: 'A probe (2026-12-05) ran 55 DS1 scenarios on a no-OpenGL GemRB with SDL_VIDEODRIVER=dummy: 55/55 pass, 9% less time, no window at all. Make it a harness mode, used automatically for scenarios that send no window input, so each run costs less and more workers fit.'
status: draft
task_state: done
verify_none: 'harness infrastructure: verified by the full DS1/DS2 suites in both video modes and the per-instance measurement'
priority: 3
size: M
depends_on: []
touches: [tools/harness.py, tools/gemrb_build.py, tools/paths.py, .okf/testing/scenario-format.md, .okf/reference/gpu-usage.md, .okf/reference/gemrb-source-build.md]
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

## Result (Claude, 2026-12-07)
- **Install**: `gemrb-build\ship-nogl-install`, `gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship-nogl -DOPENGL_BACKEND=None` (CMakeCache `OPENGL_BACKEND:STRING=None`). `gemrb_build.py` now writes `SOURCE.txt` (source commit, `-dirty`, extra `-D`) into each install; both installs carry `d34105d13` (`ship-install` stamped by hand: installed 12:41 from that clean HEAD of 12:39). `paths.GEMRB_NOGL` (`DS_GEMRB_NOGL`, empty = off). Rebuild note in [GemRB source build](/reference/gemrb-source-build.md).
- **Harness** (`tools/harness.py`): `video_mode` picks per run. A scenario with no step needing the window (`needs_window`: `click`, `key`, `type`, `press`, `view`, `continue_shown`, `continue: "mouse"`, `shots_differ`, in every `*steps` list, nested too) runs on `ship-nogl-install` with `SDL_VIDEODRIVER=dummy`, `SDL_RENDER_DRIVER=software`, its own `GemRBPath`/`PluginsPath` in the run's `harness.cfg`, `CapFPS=30` kept, no desktop. Plain `shot` steps do not need the window (no scenario compares them); a dummy run skips them with one note. Falls back to the hidden desktop when the install is missing or from another commit. `--video auto|hidden|dummy` / `DS_HARNESS_VIDEO` / scenario `"video"` force a mode; each report has a `video` line, `--all` a `video:` count. Documented in [Scenario format](/testing/scenario-format.md).
- **Coverage**: DS1 107 of 158 GemRB scenarios run with no window, DS2 18 of 30.
- **Same behaviour**: `journal_teaquetzl` in both modes: the same 5 distinct warnings/errors, plus SDL's `Unable to fetch refresh rate` on dummy; all plugins from `ship-nogl-install` (50 lines, none from `ship-install`).
- **CPU/GPU per instance** (idle in D1RG2A, side by side, two samples; table in [GPU usage](/reference/gpu-usage.md)): hidden 3.7% / 5.8% CPU of one core, 0.58% 3D, 175 MB; dummy 11.9% / 11.3% CPU, 0% 3D, 110 MB; dummy uncapped 99.7% CPU (the cap is required). The software renderer moves the drawing to the CPU: about +6-8 points of a core per instance (16 instances: about one more core of 32). A cap below 30 would save CPU but slows game time (one tick per frame at most, no catch-up), so it stays 30. The slot cap needs no recalibration: [harness-slots-recalibrate-fps](/tasks/harness-slots-recalibrate-fps.md) found neither CPU (7-14%) nor GPU binding at 16; the longest scenarios set the floor.
- **Suites**: first DS1 `--all` 165/166: `load_game` presses start-menu buttons in `return_steps`, which the first scan missed (fixed: every `*steps` key); after the fix DS1 `--all` **166/166, no reruns** (787 s; 107 dummy, 51 hidden). Gates DS1 14/14, DS2 12/12. DS2 `--all --ds2` 31/31 (18 dummy). Wall time against the hidden-only runs earlier today on this machine: DS1 787-813 s vs 811-812 s, DS2 204 s vs 206 s (the suite is bound by its longest scenarios, so the per-run saving does not show in wall time).
