---
type: task
title: 'Installer: test bundles run the ship GemRB (master + our fixes), never 0.9.5'
description: 'A test release bundle and its install point at our ship build (upstream master plus merged upstream fixes); install.py requires 0.9.6 (or a 0.9.5-git master build) and stops fetching 0.9.5.'
status: draft
task_state: done
parent: installer-launchers-real-check
priority: 2
size: M
depends_on: []
verify_none: 'installer and release packaging only, no game behaviour; checked by gemrb_fetch.py --selftest and a frozen Windows install with --gemrb'
touches: [tools/gemrb_fetch.py, tools/install.py, tools/release/, README.md]
tags: [installer, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T20:00:00Z
---

# Installer: test bundles run the ship GemRB, never 0.9.5

**From the user's launcher check (2026-12-12):** the Windows test bundle `dsport-0.0.0-launchertest-windows` installed and used the fetched official 0.9.5 (`%LOCALAPPDATA%\Dark Sun for GemRB\darksun-ds2.cfg`: `GemRBPath=...\gemrb\0.9.5`). The user: "it doesn't look like it's using the upstream master with our fixes merged in, which is not the right way to bundle this for testing ... we're assuming a 0.9.6+ build for release." Symptom seen: the fullscreen switch moved the mouse, which the upstream fullscreen cursor/window fixes on `ship` address ([ship-fullscreen-fixes](/tasks/ship-fullscreen-fixes.md), [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md)) and 0.9.5 lacks.

**Why:** players run a released GemRB, at least 0.9.6 (port decision, never-ship-own-gemrb). Until 0.9.6 is out, a test of the player path must run what 0.9.6 will be: `ship` (upstream master + merged fixes), built in `D:\Downloads\gemrb\gemrb-build\ship-install`. Testing on 0.9.5 shows bugs that are already fixed and hides real ones.

## Do
- `gemrb_fetch.py`: `MIN_GEMRB = (0, 9, 6)`, with a master build (`0.9.5-git`) accepted as newer than 0.9.5 (it already parses `-git`); no `RELEASE` to fetch until 0.9.6 has SourceForge assets with pinned hashes. With no usable GemRB found, the installer says what is needed (`--gemrb <folder>` with a 0.9.6+ build) instead of downloading 0.9.5. Update the selftest cases.
- A test bundle (`tools/release/`, label like `launchertest`): a way to name the GemRB the install uses (e.g. the bundle's install command or README tells the tester `install.exe --gemrb <ship-install>`; for the user's own PC the ship-install path), never a downloaded 0.9.5. The bundle still ships no GemRB (never-ship-own-gemrb).
- README: "0.9.6 or newer" instead of "0.9.5 or newer"; no word about downloading 0.9.5.
- Delete the stale `gemrb\0.9.5` the test install left in the user's `%LOCALAPPDATA%\Dark Sun for GemRB` once the rest of this task works (user agreed, 2026-12-12).

## Done when
`install.py` with no GemRB found does not fetch 0.9.5 and names what to pass; a Windows test install with `--gemrb` = ship-install writes cfgs pointing at it (shown from the cfg); selftests pass. The user's re-check (desktop shortcut on ship: fullscreen switch keeps the mouse where it was) goes back to [installer-launchers-real-check](/tasks/installer-launchers-real-check.md).

## Result (2026-12-17)
The installer needs GemRB 0.9.6 or newer and no longer fetches 0.9.5. It also accepts source builds that still call themselves 0.9.5: upstream master (`0.9.5-git`) and our ship build.
- **Ship is not a master checkout:** it is the v0.9.5 tag plus 27 commits of ours, and its version string is plain `0.9.5`. The `SOURCE.txt` commit stamp from `gemrb_build.py` is what tells it from the release (`gemrb_fetch.new_enough`).
- **No GemRB given:** the frozen `install.exe` (bundle `0.0.0-shiptest`) exited 1 with "no GemRB release for the installer to fetch yet ... run the installer again with --gemrb" and wrote nothing, with the old 0.9.5 not counted as usable.
- **`--gemrb` = ship-install:** the same bundle installed both games into a throwaway user folder; `darksun-ds1.cfg` and `darksun-ds2.cfg` have `GemRBPath=D:\Downloads\gemrb\gemrb-build\ship-install`. DS1 and DS2 came from two runs: the first hit a 40 minute limit during DS2 (the PC was shared with other workers), DS2 was then built with `--skip ds1`. The games were not started from these installs.
- **Test bundles:** `make_release.py <label> --test-gemrb <folder>` opens the README with the install command and records the GemRB in `VERSION`; it refuses a folder the installer would refuse (checked with the 0.9.5 one). The zip holds no GemRB.
- **Cleanup:** `%LOCALAPPDATA%\Dark Sun for GemRB\gemrb\0.9.5` is deleted. The cfgs of that install still name it, so its shortcuts do not start until the installer is run again: steps in [installer-launchers-real-check](/tasks/installer-launchers-real-check.md).
- Also fixed: `gemrb_fetch.py --find` crashed when it had an unusable GemRB to list.
