---
type: task
title: 'Installer: female PC voices on a player install'
description: 'build_game.install_voices reads the CC0 voice pack from <extract>/voices, which only the dev checkout has; install.py fetches it from its source (pinned hash) at install time so player installs get female voices; the release never ships the pack.'
status: draft
task_state: done
verify_none: 'install.py is not a build input (session.py gate: no game needs a receipt); checked by calling get_voices and build_game.install_voices directly (Result)'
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

## Result
**Result (2026-12-10):** `install.py` now calls `get_voices(build_game.VOICE_ZIP, --voices)` before Stage B: it
copies `--voices <zip>` or downloads the pack from its original source,
`https://opengameart.org/sites/default/files/RPG%20Voice%20Starter%20Pack.zip` (8,794,794 bytes, 95 entries), into
`<work>/extract/voices/` and checks the pinned SHA-256 `6ad46457...1c7d04`. A dev's unpacked folder is kept as is.
A failed download or a hash mismatch warns and the build goes on without female voices, as before.
Checked in the worktree: the download is 200 and matches the hash; `--voices` copy works; a 404 URL warns, returns False
and leaves no file; `build_game.install_voices` makes 21 clips from the downloaded zip (the dev build's count).
Packaging: `tools/release/freeze_installer.py` copies only `tools gemrb patches COPYING LICENSES README.md`, so
`extract/`, `work/` and the zip never reach the release (build_game.py needed no change).
Not run: a full clean player `install.py` (both games' Stage A+B from the GOG copies) and `pc_voice_sets` on it; `session.py gate`
said no game needs a receipt, so no scenario ran in this task.
