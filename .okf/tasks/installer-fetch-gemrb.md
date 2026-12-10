---
type: task
title: 'Installer: find GemRB, or download the official release if the player has none'
description: 'install.py looks for an installed GemRB (at least the port''s minimum version); if none is found it downloads the official GemRB release from GemRB''s GitHub releases, checks its hash and unpacks it in the per-user folder.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/paths.py]
tags: [installer, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Installer: find GemRB, or download the official release

**Opened (user, 2026-12-10):** "it should fetch it if the player does not have it installed". Consistent with "never ship our own GemRB" ([port decisions](/decisions/port-decisions.md), 2026-12-05): the installer fetches GemRB's own unmodified release, never a build of ours.

## Do
- Find: `--gemrb` if given; else the per-user folder from an earlier run; else common places (Windows Program Files and the user's folders, Linux `gemrb` on PATH / `/usr`, macOS `/Applications/gemrb.app`). Read its version (`gemrb --version` or the release's version file) and require the port's minimum (`MIN_GEMRB`, one constant, raised as upstream fixes are released).
- Fetch when none qualifies: the latest release asset for the platform from `https://github.com/gemrb/gemrb/releases` (Windows zip, macOS dmg/app, Linux AppImage or a message to install the distro package if no asset exists); the asset name, size and SHA-256 pinned per release in a small table, so a changed file is refused; unpack into the per-user folder ([installer-player-defaults](/tasks/installer-player-defaults.md)). Say what is downloaded and from where before it starts.
- Offline or refused download: a clear message with the release URL and the `--gemrb` option.
- Never write into an existing GemRB install (`install.py` already writes nothing there).

## Done when
On a Windows account without GemRB, the installer downloads and verifies the official release and the game launches with it; with an older GemRB installed it says the minimum and fetches a current one.
