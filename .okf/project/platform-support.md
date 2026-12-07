---
type: reference
title: "Platform support (Windows, macOS, Linux)"
description: "Will the port work on Mac and Linux? Audit of the tools (2026-11-27): the game side is portable, install/build need four small fixes, the harness stays Windows-only."
status: draft
tags: [platform, install, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# Platform support (Windows, macOS, Linux)

## Answer
**Yes, with work on the install/build tools; the game itself needs none.** What a user plays is converted data plus our GUIScripts, run by GemRB, which builds on all three platforms. The conversion (`tools/install.py` -> `build_game.py`) is plain Python 3 (stdlib + Pillow + numpy, no Win32 calls; music uses FluidSynth when present, see [music conversion](/conversion/music-conversion.md), else a pure-numpy fallback), so it runs anywhere once the gaps below are fixed. Only the developer test harness is Windows-only, and it may stay so.

Which tool must run where (default taken from [mac-linux-support](/tasks/mac-linux-support.md); the user can overrule it):

| Tool | Who runs it | Platforms |
|---|---|---|
| `install.py`, `build_game.py` and what they import (`dump_records`, `rules`, `translate/`, `plain/`, ...) | end user | Windows, macOS, Linux |
| `harness.py`, `run_capture.ps1`, `tests/` scenarios | developer | Windows only |
| `session.py`, `okf_tasks.py` | developer | portable already (git + stdlib) |

## Audit (2026-11-27, at 9b9da83)
Found by grepping `tools/` for `win32`, `windll`, `ctypes`, `msvcrt`, `.exe`, `Scripts/`, hard-coded file names and `open()` without an encoding.

1. **GemRB layout assumed to be the Windows zip** (`install.py` `GEMRB_NEEDS`, `paths.GEMRB`, `build_game.write_cfgs`). The tools expect one folder holding `gemrb.exe`, `plugins/`, `GUIScripts/`, `demo/`, `unhardcoded/`, `override/`, and write `GemRBPath=<it>`, `PluginsPath=<it>/plugins`. On Linux an installed GemRB splits these: binary in `bin/gemrb`, plugins in `lib/gemrb/plugins`, data in `share/gemrb` (layout from GemRB's CMake defaults, not verified here); on macOS they sit inside `GemRB.app/Contents` (also unverified). The launch hint prints `gemrb.exe`. Fix: [portable-gemrb-layout](/tasks/portable-gemrb-layout.md).
   - **Fixed 2026-12-06:** `paths.gemrb_layout(root)` splits `$DS_GEMRB` into `GEMRB_BIN`, `GEMRB_PLUGINS`, `GEMRB_DATA` (each overridable: `DS_GEMRB_BIN` / `DS_GEMRB_PLUGINS` / `DS_GEMRB_DATA`); `DEMO` is `GEMRB_DATA/demo`, the cfg writes `GemRBPath=GEMRB_DATA`, `PluginsPath=GEMRB_PLUGINS`, and `install.py` checks all three and prints the launch command quoted for the OS. Layouts, read from GemRB's `cmake/Helpers.cmake` `CONFIGURE_DIRECTORY_LAYOUT` and `gemrb/CMakeLists.txt`: **home** (Windows default: all in one folder), **fhs** (Linux default: `bin/gemrb`, `lib${LIBDIR_SUFFIX}/gemrb/plugins`, `share/gemrb` holding `GUIScripts`, `override`, `unhardcoded`, `demo`), **opt** (`lib/plugins`, data straight in `share/`), **bundle** (macOS: `gemrb.app/Contents/MacOS/gemrb`, plugins in `Contents/PlugIns`, the data folders in `Contents/Resources`; `--gemrb` may name the `.app` or the folder holding it). Checked with fake trees of each layout (verification passes, cfg paths right, a missing plugins folder is named); not yet with a real Linux or macOS GemRB ([multi-platform-builds](/tasks/multi-platform-builds.md)). The harness and `gemrb_*_test.py` probes still use `paths.GEMRB/gemrb.exe` (Windows-only developer tools).
2. **Case of the original game's file names.** `dump_records`, `dump_assets`, `region`, `portraits`, `rules` and `build_game` open `GPLDATA.GFF`, `RESOURCE.GFF`, `SEGOBJEX.GFF`, `RGN001.GFF`, `DSUN.EXE` by their upper-case names; only `install.py`'s verification looks them up case-insensitively. On Linux (case-sensitive) a copy with lower-case names (innoextract, some DOS copies) fails. macOS's default file system ignores case. Our own output names are mixed case (5658 files with capitals, e.g. `G0010001.DLG`, `*.bmp`): GemRB finds them on a case-sensitive file system only with `CaseSensitive=1` in the cfg (GemRB.cfg.sample: "no effect on Windows"), which `write_cfgs` does not write. Fix: [case-insensitive-inputs](/tasks/case-insensitive-inputs.md).
   - **Fixed 2026-12-04:** every tool opens the original game's files through `gff.game_file(root, 'NAME.GFF')`, which returns the file as cased on disk (the joined upper-case name when there is none, so `os.path.exists` still answers "missing"); loose `*.VOC` and `RGN*.GFF` are listed in any case. Checked by opening a lower-cased DS1 copy with `exists`/`isfile`/`open` patched to be case-sensitive. Windows gives no unprivileged case-sensitive folder (`fsutil file setCaseSensitiveInfo` needs admin), and WSL folders under `/mnt/d` are case-insensitive.
   - **The cfg needs no `CaseSensitive` line.** The sample's comment is misleading: in our 0.9.5 source (`InterfaceConfig.h`, `VFS.cpp` `ResolveCase`) the default is already `true` on every non-Windows build, and on Windows setting it to 1 *turns on* `ResolveCase`'s directory scan for every lookup that misses, which only costs time. So `write_cfgs` stays as it is.
3. **Text encoding and line endings.** 27 text-mode `open()` calls (2DA, cfg, JSON) give no `encoding` or `newline`, so they use the locale (cp1252 on Windows, UTF-8 elsewhere) and write CRLF on Windows, LF elsewhere. Today they carry ASCII (JSON is dumped with `ensure_ascii`), so this is harmless but makes builds differ by OS. `gen_ids.py` and `rules.py` already pin `newline='\r\n'`. No `requirements.txt` exists (the venv has Python 3.13, Pillow 13.0, numpy 2.5), and the docs say `.venv/Scripts/python.exe` (Linux/macOS venvs use `.venv/bin/python`). Fix: [portable-python-env](/tasks/portable-python-env.md).
4. **Harness is Win32** (`harness.py`: `ctypes.windll` user32/gdi32/kernel32, `CreateDesktopW` hidden desktops, `msvcrt.get_osfhandle`, `gemrb.exe`; `run_capture.ps1` is PowerShell). Developer-only: stays Windows. A port would use `subprocess` plus Xvfb or SDL's offscreen video driver instead of hidden desktops; not planned.
5. **Portable already:** `paths.py` (`os.path` throughout, handles `\` in a worktree's gitdir), `session.py` (git, `os.open` lock), the cfg paths (built with `os.path.join`, so native separators), GUIScripts (Python imports are case-checked on Windows too, so their names already match).

## Not tried yet
Install + build under Linux: WSL (Ubuntu) is installed but would not start on 2026-11-27 (`HCS/ERROR_NO_SYSTEM_RESOURCES`, other sessions were building; a full build can peak near 11 GB). That trial, and running the result in a Linux and a macOS GemRB, is step 2 of [multi-platform-builds](/tasks/multi-platform-builds.md), after the three fix tasks.
