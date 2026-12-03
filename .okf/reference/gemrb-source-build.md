---
type: reference
title: "Building GemRB from source"
description: "tools/gemrb_build.py: a RelWithDebInfo GemRB build with .pdb files from a gemrb-wt worktree into gemrb-build\\<name>-install, and how to read crash dumps with it."
status: draft
tags: [gemrb, build, debugging, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T09:00:00Z
sources:
  - id: tool
    resource: tools/gemrb_build.py
    title: "The build script"
  - id: tracy
    resource: /reference/tracy-profiling.md
    title: "The first source build (Tracy), whose recipe this reuses"
---

# Building GemRB from source

`tools/gemrb_build.py <source> <name>` configures, builds and installs a GemRB source tree. The build goes to `D:\Downloads\gemrb\gemrb-build\<name>`, the install to `D:\Downloads\gemrb\gemrb-build\<name>-install`, and the full log to `D:\Downloads\gemrb\gemrb-build\<name>.log`. The console gets one line per step and, on failure, the error lines. The default config is RelWithDebInfo, and the linker `.pdb` of each `.exe`/`.dll` is copied next to it in the install. Layout: [Repository layout](/reference/repository-layout.md#workspace-outside-the-repo-since-2026-12-01).

```
& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship
```
- `--only configure|build|install` runs one step; extra `-D...` arguments go to configure (e.g. `-DUSE_TRACY=ON`).
- Fixed settings: VS 2022 generator, x64, `-DSDL_BACKEND=SDL2 -DOPENGL_BACKEND=OpenGL` (as the shipped binary: its log says `Renderer: opengl`; with `None` SDL picks direct3d11), the VS BuildTools vcpkg toolchain, triplet x64-windows, and the shared `D:\Downloads\gemrb\gemrb-build\vcpkg_installed` (GemRB's CMake runs `vcpkg install` from `platforms/windows`; with the tree present it only checks it, a few seconds). `C:\Program Files\CMake\bin\cmake.exe` 3.25, not VS's bundled 3.31 ([Profiling with Tracy](/reference/tracy-profiling.md#build-recipe)).
- The build is out of tree: the source worktree stays clean, so the read-only `gemrb-wt\ship` can be built directly.
- It refuses to install into the workspace root (the shipped binary).
- **SDL2.dll comes from the shipped binary, not vcpkg.** After install the tool replaces vcpkg's `SDL2.dll` with the shipped one, kept in `D:\Downloads\gemrb\gemrb-build\runtime\SDL2.dll` (copied from the workspace root on the first run, so it survives the binary's deletion); vcpkg's stays next to it as `SDL2.dll.vcpkg`. Both are SDL 2.0.22 built with MSVC, but with vcpkg's the same 13 click scenarios fail on every run: the cursor stays at the window's top left on the harness's hidden desktop, so every posted click misses ("click: the creature is off screen", "dialog did not start"). It was not the renderer (same failures with direct3d11 and opengl). **Why** ([sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md)): both DLLs are vcpkg builds (vcpkg's of SDL commit `53dea98`, the release-2.0.22 tag; the shipped one's PDB path is `C:\Tools\vcpkg\...`, an AppVeyor vcpkg, source revision unknown: it lacks the string `Could not retrieve EGL function eglDestroyContext` that vcpkg's has). Both show the same bug; what differs is the garbage. Each posted `WM_MOUSEMOVE` makes SDL call `TrackMouseEvent`, and on the hidden desktop Windows answers at once with `WM_MOUSELEAVE`. SDL 2.0.22's handler calls `GetCursorPos`, which fails there (`ERROR_ACCESS_DENIED`: only the input desktop may read the cursor), ignores the failure, and sends a motion to the uninitialised `POINT`, which `SDL_UpdateMouseFocus` clamps to a window edge or corner. Button events use SDL's stored position, not `lParam`. So where SDL's mouse ends after each move is stack garbage: in `tools/sdl_hidden_probe.py` (ctypes, no GemRB) both DLLs land on (0,479) or (639,479) of a 640x480 window, varying between runs; inside GemRB vcpkg's lands at the top left (edge scrolling, then every click misses) and the shipped one's happens to be harmless. `center_on_cursor`'s premise ("SDL resets its mouse to the real cursor at screen (0,0)") was wrong; the shipped DLL passing is luck, not a fix. Real play is not affected: on the input desktop `GetCursorPos` succeeds. Keep the shipped DLL until the harness stops depending on SDL's leave handling: [harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md). The other vcpkg DLLs differ from the shipped ones too, but the suite passes with them.
- **No posted-message click sequence fixes it** ([harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md), from SDL 2.0.22's source in `D:\Downloads\gemrb\gemrb-build\vcpkg_installed\vcpkg\blds\sdl2\src\...\src\video\windows\SDL_windowsevents.c` and GemRB's `core/GUI/GameControl.cpp`). `WM_MOUSEMOVE` arms `TrackMouseEvent` whenever `data->mouse_tracked` is false, and every `WM_MOUSELEAVE` clears it, so every posted move is followed by one leave; `WIN_PumpEvents` and GemRB's `SDL_PollEvent` loop drain the whole queue in one frame, so the leave's garbage motion is always the last position GemRB sees before it draws. GameControl takes the click's meaning from per-frame state, not from the button event: `UpdateCursor()` (in `DrawSelf`) sets `lastCursor`/`overMe` from `screenMousePos`, which every motion event overwrites (`OnGlobalMouseMove`), and `OnMouseUp` switches on `lastCursor` (talk, attack, pick) and `overMe`. Posting move, down and up back to back puts the buttons at the right point but leaves `lastCursor` from the garbage point (a creature click becomes a selection). The leave handler skips the garbage only under mouse capture (`SDL_WINDOW_MOUSE_CAPTURE`), relative mode or a minimised window: auto-capture uses `SDL_GetKeyboardFocus()`, which SDL sets only when `GetForegroundWindow()` is the window, never true on the hidden desktop (probe: `kbdfocus False`, `fg False`); relative mode needs the app; minimising breaks screenshots. No hint changes this. Newer SDL2 does not either: release-2.26.5 and release-2.30.9 still call `GetCursorPos` unchecked on an uninitialised `POINT` in `WM_MOUSELEAVE` (only `WIN_UpdateMouseCapture` checks it). SDL3 (and so sdl2-compat) reads `GetMessagePos()` there instead (a82f70dc2), which is defined but on the hidden desktop still puts the leave motion outside the window: the probe on that change backported lands on (639,479) every run ([sdl-mouseleave-upstream-fix](/tasks/sdl-mouseleave-upstream-fix.md)). Edge scrolling alone could be switched off for harness runs with a negative `EdgeScrollOffset` in the cfg (`int8_t`, read by `atoi`; `GameControl` grows its no-scroll mask by it), but that does not fix `lastCursor`.

## The ship build (2026-12-01)
`gemrb-wt\ship` (b33f0e7) as `ship`: configure 18 s (first run), build 125 s, install 3 s; 46 `.pdb` files (gemrb.exe, gemrb_core.dll, 44 plugins), install 370 MB with its own `Shaders\`. No junctions to the game folders are needed (the cfg names GamePath).

Full scenario suite on the worktree's game build: shipped binary 74/74 (`pickup_pile` flaky once); `ship-install` 74/74 with no flakes. Since [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md) (2026-12-01) `DS_GEMRB` defaults to `ship-install`: development runs our build of the `ship` branch (the shipped commit plus our pending fixes, each one an upstream-PR task); end users get a released GemRB, so the port must not depend on a fix upstream has not released. Launch the game with `D:\Downloads\gemrb\gemrb-build\ship-install\gemrb.exe -c <dsport>\build\darksun-ds1.cfg`.

## Running a build
`DS_GEMRB` must be set both when the cfgs are written (`GemRBPath`/`PluginsPath` in `build/darksun-ds1*.cfg`) and when the harness runs (it launches `<GEMRB>\gemrb.exe` with that cwd):
```
$env:DS_GEMRB='D:\Downloads\gemrb\gemrb-build\ship-install'
& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" -c "import sys; sys.path.insert(0,'tools'); import build_game; build_game.write_cfgs()"
& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all
```
Afterwards run `write_cfgs()` again without `DS_GEMRB`, or the next plain run silently loads this build's plugins. Check `run.log` for `Loading Plugins from ...gemrb-build\<name>-install\plugins`. The [Tracy build](/reference/tracy-profiling.md) was made with `OPENGL_BACKEND=None` and vcpkg's SDL2: fine for a profile without clicks, but expect the click scenarios to fail on it.

## Master builds (2026-12-01)
A build of upstream master runs Dark Sun since [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) (2026-12-02: `clastext.2da`, `slottype.2da` `SAVEORDER`; 86 scenarios pass, the rest filed, see [GemRB reference](/reference/gemrb-reference.md), "Running on GemRB master"). The Stage A output must come from a `rules.py` that writes `clastext.2da`: master's demo ships an empty one, which Stage B copies and only our Stage A table replaces. A worktree can build both stages on its own `work/` (no `DS_WORK`): copying main's `work/ds1/src` mid-way through another worker's Stage A gives a half tree, so take `buildlock.held(<main work>)` while copying. Its bundled demo game runs: a cfg with `GameType=demo` and `GamePath=<install>\demo`. **Capturing its audio** (no speakers needed, [upstream-music-channels](/tasks/upstream-music-channels.md)): OpenAL via an `ALSOFT_CONF` ini with `[general] drivers=wave`, `excludefx=eaxreverb,reverb` (else the demo's music is silent: [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md)) and `[wave] file=<out.wav>` (the header is not finalised when the process is killed: read the bytes after `data`); SDL via `SDL_AUDIODRIVER=disk` + `SDL_DISKAUDIOFILE=<out.raw>` (raw S16 stereo 22050 Hz). Do not pass `-q`: it disables audio. The demo starts with `music\MX0100\MX0100A.*` as its music. `tools/gemrb_fullscreen_probe.py <install dir> [WxH] [trips] [--max] [--resize=WxH] [--startfull] [--fg]` starts the demo on a hidden desktop, presses Ctrl+F by posted key messages and prints the window's client area, outer rectangle and frame after each switch (scratch files in `build/fsprobe`). The unit tests (`-DUSE_TESTS=ON`, then `ctest -C RelWithDebInfo --test-dir <build>`) report one failure on unmodified master: [gemrb-ctest-local](/tasks/gemrb-ctest-local.md).

## Reading a crash dump
Windows writes dumps to `%LOCALAPPDATA%\CrashDumps`; WinDbg's cdb is `%LOCALAPPDATA%\Microsoft\WindowsApps\cdbX64.exe`.
```
& "$env:LOCALAPPDATA\Microsoft\WindowsApps\cdbX64.exe" -z <dump> -c ".ecxr; kn; q"
```
With a source build each frame shows the function and `file(line)` in the `gemrb-wt` source. The binary records its pdb's absolute path, and the copy in the install is found too. A dump of the shipped prebuilt binary has no pdb anywhere, so it only shows nearest exports: reproduce the crash with a source build. Checked without a crash: `cdbX64 -z ...\ship-install\gemrb_core.dll -c "lm m gemrb_core; ln gemrb_core!GemRB::Game::LoadMap; q"` reports `private pdb symbols` and `gemrb-wt\ship\gemrb\core\Game.cpp(857)`.
