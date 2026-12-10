---
type: task
title: 'Installer: fetch FluidSynth into the per-user folder in a release'
description: 'In an unpacked release paths.FLUIDSYNTH is the folder above the release (ROOT/fluidsynth), so a player installing from Downloads gets Downloads\fluidsynth; put it in paths.user_data_dir() instead.'
status: draft
task_state: proposed
priority: 5
size: S
parent: installer-standalone-exe
depends_on: []
touches: [tools/paths.py, tools/fetch_fluidsynth.py]
tags: [installer, release]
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
