---
type: task
title: 'Installer: female PC voices on a player install'
description: 'build_game.install_voices reads the CC0 voice pack from <extract>/voices, which only the dev checkout has; install.py fetches it from its source (pinned hash) at install time so player installs get female voices; the release never ships the pack.'
status: draft
task_state: open
parent: installer-ds2
priority: 6
size: S
depends_on: []
touches: [tools/install.py, tools/build_game.py]
tags: [installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# Installer: female PC voices on a player install

**Proposed (agent, 2026-12-10)** from [installer-ds2](/tasks/installer-ds2.md).

## Now
A clean `install.py` run (DS1 or DS2) sets `DS_EXTRACT=<work>/extract`, where there is no `voices/RPG Voice Starter Pack.zip`, so Stage B prints `WARNING ... missing: no female PC voices (task pc-voice-female)` and the game has no female voice sets (seen on the clean DS2 install, 2026-12-10).

**Decision (user, 2026-12-10):** the release does not distribute the voice pack: not in the zip, not in the
standalone exe, not from a mirror we host. The player's install.py downloads it from its original source.

## Do
- install.py gets the pack the way it gets FluidSynth (`fetch_fluidsynth.py`): download from its original CC0
  source with a pinned SHA-256 into the per-user folder (a `--voices <zip>` option for an offline copy the player
  already has); `install_voices` reads it from there. If the download fails, warn and install without female
  voices, as now.
- Check that `release-zip` / `installer-standalone-exe` packaging never picks up `voices/` or the zip.

## Done when
A clean install has `female1`-`female3` sounds and `pc_voice_sets` passes on it, and the release package
contains no part of the voice pack.

## Justification
Players who install through install.py silently lose a feature that dev builds have.
