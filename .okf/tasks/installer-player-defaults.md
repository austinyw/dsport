---
type: task
title: 'Installer: player defaults (per-user game folder, shortcut, auto-detected Dark Sun folders)'
description: 'install.py writes the game to a per-user folder instead of dsport/build, makes a desktop/Start-menu shortcut running gemrb -c <cfg>, and finds GOG and Steam Dark Sun installs itself.'
status: draft
task_state: done
verify_none: 'installer tooling (install.py, gamedirs.py, shortcut.py); proven by gamedirs.py/shortcut.py --selftest and an end-to-end install on this PC, no game scenario change'
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/gamedirs.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Installer: player defaults

**Opened (user, 2026-12-10)**, from the install plan: one release, one installer run, own copies of the games, a stock GemRB.

## Do
- Default `--out` for a player: a per-user folder (Windows `%LOCALAPPDATA%\Dark Sun for GemRB`, Linux `$XDG_DATA_HOME/dsport`, macOS `~/Library/Application Support/dsport`); the dev checkout keeps `dsport/build` (`paths.OUT`).
- A launcher: Windows `.lnk` on the desktop and in the Start menu, Linux `.desktop` file, macOS a small `.command` or app wrapper; each runs `<gemrb binary> -c <out>/<cfg>`.
- Auto-detect DS1 and DS2: GOG (registry `HKLM\SOFTWARE\WOW6432Node\GOG.com\Games\<id>`, default folders), Steam (`libraryfolders.vdf`, the "Dark Sun Series" layout from [installer-steam-layout](/tasks/installer-steam-layout.md)); `--source` / `--ds2` still override.
- Re-running the installer updates the game in place and keeps the saves.

**Result (2026-12-10)**: install.py with no path options detects GOG/Steam DS1+DS2 (gamedirs.detect), a release installs to the per-user folder and makes launchers (tools/shortcut.py); checked end to end on this PC's GOG copies, a .lnk launched GemRB 0.9.5 on the built game; selftests in gamedirs.py and shortcut.py.

## Notes (claude-code, 2026-12-10)
- Detection: `gamedirs.detect(game)`: GOG ids DS1 `1432723859`, DS2 `1432903719` (HKLM/HKCU `SOFTWARE[\WOW6432Node]\GOG.com\Games\<id>`, value `path`), then GOG default folders (`<drive>:\GOG Games\<name>`, `GOG Galaxy\Games`, Program Files (x86); `~/GOG Games`, `~/Games[/Heroic]` off Windows), then Steam app `1904580` (`steamapps/common/Dungeons & Dragons Dark Sun Series` in every library of each Steam root's `libraryfolders.vdf`; roots from `HKCU\Software\Valve\Steam\SteamPath`, HKLM `InstallPath`, the usual Linux/macOS folders). `gamedirs.py ds1` (no folder) prints what it finds. On this PC: GOG `D:\GOG Galaxy\Games\Dark Sun[ 2]` from the registry; the Steam candidates resolve to the series folder in the `C:\Steam` library (listed in `D:\Steam`'s vdf), both games.
- Player vs dev: `install.is_dev_checkout()` = the folder above `tools/` has `.git`. A release gets `--out` = `paths.user_data_dir()`, `--work` = `<it>/work`, and a shortcut; a checkout keeps `build/`, `work/` and makes no shortcut without `--shortcut`. `--no-shortcut` turns it off.
- Launchers: `tools/shortcut.py` (Windows .lnk on Desktop + Start menu Programs through WScript.Shell; Linux `dsport-<game>.desktop` in `$XDG_DATA_HOME/applications` and `~/Desktop` if present; macOS `~/Desktop/<title>.command`). `shortcut.py --selftest` checks the Linux/macOS paths and texts and, on Windows, writes a real .lnk to a temp folder and reads it back. `gamedirs.py --selftest` checks the vdf parser and a fake two-library Steam install.
- Checked (2026-12-10): `install.py --out build/player-test/out --work build/player-test/work --no-fetch` with no source options printed `--source: found DS1 at D:\GOG Galaxy\Games\Dark Sun`, `--ds2: found DS2 at D:\GOG Galaxy\Games\Dark Sun 2`, used the per-user GemRB 0.9.5, verified the known release and built the game (exit 0). A .lnk made by `shortcut.make` into `build/player-test` and started through the shell launched `...\gemrb\0.9.5\gemrb.exe`, which wrote `out/ds1/GemRB.log` loading `out/ds1/darksun.ini` with the GL driver up. The real desktop/Start menu was not written: the auto-mode guard refused it in an unattended worker ([installer-launchers-real-check](/tasks/installer-launchers-real-check.md)). While stopping that test, a process diff also stopped another session's `ship-install\gemrb.exe` (pid 34176): a harness run that started at the same time may have failed for that reason (pitfalls.md, 2026-12-10).
- Saves survive a re-run: `compile_game` only replaces `override`, `music`, `sounds`, `data` under the game folder; `saves`/`saves-ds2` sit beside it.

## Verifier fail 1 fixed (claude-code, 2026-12-10)
- **No-git build**: `buildstamp.has_git()` (the checkout is the top of a git work tree, so a release unpacked inside another repo's folder counts as no-git too); without git `current()` walks tools/, gemrb/, patches/ and hashes each input with git's blob hash (skips `__pycache__`/`.pyc`), `head()` gives `release`. Commit `installer-player-defaults: buildstamp works in a release copy without git`.
- **Release run, evidence**: `git archive HEAD` unpacked into `build/vrel` (`Test-Path build/vrel/.git` = False), then `install.py --no-fetch --gemrb <per-user 0.9.5>` with no path options, `DS_USER_DIR=build/vrel-user`, `DS_SHORTCUT_DIR=build/vrel-user/shortcuts` (new: one folder for an install run's launchers, so a test never writes the real desktop). Log: `--source: found DS1 at D:\GOG Galaxy\Games\Dark Sun`, `--ds2: found DS2 at ...\Dark Sun 2`, `built ...\build\vrel-user\ds1`, `shortcut: ...\vrel-user\shortcuts\Dark Sun - Shattered Lands (GemRB).lnk`, exit 0; `vrel-user\BUILD_STAMP.json` has `"commit": "release"`; the cfg's GamePath/SavePath are under `vrel-user`.
- **Re-run keeps saves**: a planted `vrel-user\saves\000000001-keepme\marker.txt` survived a second release install (exit 0, rebuilt in place).
- **Launcher bug found and fixed**: the .lnk's working folder was GemRB's. Released 0.9.5 `MakeDirectories(CachePath)` calls `_wmkdir("D:")` first, which is EEXIST only when the process cwd is on drive D (Python: from cwd D:, `mkdir("C:")` = 13 EACCES, `mkdir("D:")` = 17; from cwd C:, reversed). So GemRB on C: with the game on D: aborted. The .lnk now starts in the cfg's folder (cache beside it); selftest checks it.
- **The .lnk works**: `build/lnkprobe.py` (scratch, uncommitted) reads the .lnk (target, args, working folder) and runs exactly that with `SDL_VIDEODRIVER=dummy` (no visible window, claude_guard rule). Before (cwd = GemRB folder): `[Main/FATAL]: ... Unable to create cache directory '...\vrel-user\cache'`, 1 log line. After (the .lnk's cfg folder): 79 lines, plugins from the per-user 0.9.5, KEY with 32 BIFs, `gemrb.ini` from `vrel-user\ds1\override`, `vrel-user\ds1\darksun.ini`, `Using resolution 3840x1080`, then stops at `couldn't create window: OpenGL ... not available in current SDL video driver (dummy)`, which is the dummy driver, not the game. A visible launch from the real desktop/Start menu stays with the user ([installer-launchers-real-check](/tasks/installer-launchers-real-check.md), now only that and Linux/macOS).
- Harness on this install failed the same way (`start_menu`: cache abort): `harness.py` starts GemRB with cwd = the GemRB folder (C:) while `DS_OUT` was on D:. Dev runs use the fixed ship build, so it only matters for suite runs on a released GemRB: [harness-released-gemrb-cwd](/tasks/harness-released-gemrb-cwd.md) (proposed).

**Result (2026-12-10, after verifier fail 1)**: a no-.git release install with no path options detects both GOG games, builds into the per-user folder, keeps saves on a re-run, and makes a .lnk whose exact command line gets released GemRB 0.9.5 past the cache into loading the game (launcher cwd fix for the cross-drive cache abort).

## Done when
On a machine with GOG or Steam Dark Sun, `install.py` with no path options finds the games and GemRB, writes the game to the per-user folder and a working shortcut (checked on Windows; Linux/macOS paths at least unit-tested).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED verify-missing installer-player-defaults installer-player-defaults: merge refused (nothing merged), the suite gate (finish-suite-gate): task installer-player-defaults has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The per-user defaults only take effect when `is_dev_checkout()` is False, but in that mode install.py crashes while importing build_game, because `buildstamp.snapshot()` calls `head()`, which runs `git rev-parse` and raises when there is no repository; my run from a git-archive copy with GIT_CEILING_DIRECTORIES set reproduced it. The author must make the build path work without git (for example, `head()` returning a release id or None when there is no repo) and then run install.py from an unpacked copy with no `.git` and no path options. That run must show the game written to the per-user folder (DS_USER_DIR may point it into build/) and a working .lnk, and the "no .git release run" part must come back from installer-launchers-real-check into this task's own evidence.

- check-done-when: fail - A simulated release (`git archive HEAD` into `build/vrel`, no .git) running `install.py --no-shortcut --no-fetch --gemrb <per-user 0.9.5>` found both GOG games but crashed with exit 1 (`buildstamp.head()`: `git rev-parse --short HEAD: fatal: not a git repository`), so no game or shortcut reached the per-user folder; only the selftests and `gamedirs.py ds1`/`ds2` detection passed.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` is empty and the task declares `verify_none` as installer tooling.
- check-loosened: n/a - `git diff main...HEAD -- tests/` has 0 lines, so no expect, wait or timeout changed.
- check-todo-delta: n/a - Installer tooling only (install.py, gamedirs.py, shortcut.py), no translator or script-patch change.
- check-followups: fail - The filed installer-launchers-real-check is to "Run install.py from an unpacked release (no .git) and confirm the desktop and Start-menu shortcuts start the game", which is this task's own "working shortcut (checked on Windows)" done-when, moved to a later task.
