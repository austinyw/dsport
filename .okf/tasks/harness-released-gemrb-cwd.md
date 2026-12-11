---
type: task
title: 'Harness: start GemRB in the build folder so a released GemRB on another drive runs'
description: 'harness.py starts GemRB with cwd = the GemRB folder; released 0.9.5 then aborts ("Unable to create cache directory") when DS_OUT is on another drive. Start it in a folder on the cache drive instead.'
status: draft
task_state: done
verify: [start_menu]
priority: 6
size: S
parent: installer-player-defaults
depends_on: []
touches: [tools/harness.py]
tags: [harness, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T20:00:00Z
---

# Harness: start GemRB in the build folder

**Why**: in [installer-player-defaults](/tasks/installer-player-defaults.md) a `start_menu` run on a release install (`DS_OUT` on D:, `DS_GEMRB` = per-user 0.9.5 on C:) failed at once: `[Main/FATAL]: ... Unable to create cache directory`. `harness.py` runs `Popen(argv, cwd=GEMRB)` (and `cwd=nogl`); released 0.9.5 `MakeDirectories` calls `_wmkdir("D:")`, EEXIST only when the cwd is on that drive (upstream gemrb#2625/#2626 fixes it; our ship build has the fix, so dev runs pass). The installer's launcher got the same fix (start in the cfg's folder). Needed only to run the suite against a released GemRB (we never ship our own GemRB: players run a released build).

## Do
- Start GemRB with cwd = the run folder or `LAY` output folder (on the CachePath drive); check nothing reads relative paths from GemRB's folder (DLLs load from the exe's folder).
- Prove: `start_menu` with `DS_GEMRB` = a released 0.9.5 on C: and `DS_OUT` on D: passes; the ship-build suite still passes.

## Done when
A scenario runs on a released GemRB whose drive differs from `DS_OUT`.

## Result (2026-12-11)

`harness.py` starts GemRB with cwd = the run folder (`cur`: `build/harness/current` or a slot folder, on DS_OUT's drive) for all three launch paths (no-GL, hidden desktop, visible). It also copies GemRB's `Shaders/` (2 files, 1934 bytes) into the run folder. Without the copy, released 0.9.5 aborts at shader setup instead: its GL driver opens `Shaders/*.glsl` relative to the cwd, because in v0.9.5 `BinaryPath()` = `config.AbsoluteGemRBPath` and `LoadFromArgs` never fills that from argv[0]. Every cfg path is absolute, and no GUIScript uses the cwd (grep `getcwd`: none).

Evidence, with `DS_GEMRB` = `%LOCALAPPDATA%\Dark Sun for GemRB\gemrb\0.9.5` (C:) and the worktree's `build_game.py b` cfgs pointing at it (DS_OUT on D:):
- HEAD~ harness (cwd = GemRB): `start_menu` FAIL, 1 log line `[Main/FATAL]: ... Unable to create cache directory '...\build\cache'`.
- cwd = run folder, no shader copy: FAIL, `GLSLProgram error: Can't open file: Shaders/SDLTextureV.glsl`, `Cannot initialize shaders`.
- cwd = run folder + `Shaders/` copy: `scenario start_menu: PASS expects 0/0, 17s, end: steps done` (opengl renderer, 1280x720, shots menu/picker).
- Cfgs then rebuilt against `ship-install` (stage b); the gate below covers the ship build.

Follow-up: the installer's launcher has the same shader problem ([installer-launcher-shaders](/tasks/installer-launcher-shaders.md), proposed).
