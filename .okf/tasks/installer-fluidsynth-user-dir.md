---
type: task
title: 'Installer: fetch FluidSynth into the per-user folder in a release'
description: 'In an unpacked release paths.FLUIDSYNTH is the folder above the release (ROOT/fluidsynth), so a player installing from Downloads gets Downloads\fluidsynth; put it in paths.user_data_dir() instead.'
status: draft
task_state: done
priority: 5
size: S
parent: installer-standalone-exe
depends_on: []
touches: [tools/paths.py, tools/fetch_fluidsynth.py]
tags: [installer, release]
verify_none: 'checkout paths unchanged (paths.py prints the same FLUIDSYNTH); the release branch was checked by hand, see Result'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:10:00Z
---

# Installer: fetch FluidSynth into the per-user folder in a release

**Why:** found in [installer-standalone-exe](/tasks/installer-standalone-exe.md): `paths.FLUIDSYNTH` defaults to `ROOT/fluidsynth` with `ROOT = dirname(MAIN)` (`tools/paths.py:190`). In a checkout that is the shared `D:\Downloads\gemrb\fluidsynth`; in an unpacked release (frozen or not) it is the folder holding the release, e.g. the player's `Downloads\fluidsynth`, outside the per-user folder where the game, work files and a fetched GemRB go. The frozen check passed `--fluidsynth`, so it never hit this.

## Do
- In a release (no `.git`, as `install.is_dev_checkout`), default `FLUIDSYNTH` to `paths.user_data_dir()/fluidsynth`; a checkout keeps `ROOT/fluidsynth`. `$DS_FLUIDSYNTH_DIR` still overrides.
- Check: an unpacked release with no `--fluidsynth` and no FluidSynth on PATH fetches into the per-user folder (set `DS_USER_DIR` to a scratch folder).

## Done when
A release install leaves nothing outside the per-user folder and its own folder.

## Result
Done (2026-12-11). `tools/paths.py`: new `IS_RELEASE` (no `.git` in CHECKOUT, the same test as `install.is_dev_checkout`); `FLUIDSYNTH` defaults to `user_data_dir()/fluidsynth` in a release, `ROOT/fluidsynth` in a checkout, `$DS_FLUIDSYNTH_DIR` still first. `install.py` and `music.py` reach it only through `paths.FLUIDSYNTH`.
Check: copied `tools/` to `build/relcheck/rel` (no `.git`), `DS_USER_DIR=build/relcheck/user`, ran `rel/tools/fetch_fluidsynth.py --sf2 <shared sf2>`: it downloaded the FluidSynth zip into `user/fluidsynth/bin` (fluidsynth.exe, SDL3.dll, libfluidsynth-3.dll) and the sf2 into `user/fluidsynth`; `build/relcheck` held only `rel` and `user` afterwards (no `fluidsynth` beside the release). In the worktree `paths.py` still prints `FLUIDSYNTH D:\Downloads\gemrb\fluidsynth`.
