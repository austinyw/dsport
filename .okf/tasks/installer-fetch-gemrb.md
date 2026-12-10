---
type: task
title: 'Installer: find GemRB, or download the official release if the player has none'
description: 'install.py looks for an installed GemRB (at least the port''s minimum version); if none is found it downloads the official GemRB release from GemRB''s GitHub releases, checks its hash and unpacks it in the per-user folder.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/paths.py, tools/gemrb_fetch.py]
verify_none: 'installer path, not reachable from a gate scenario: gemrb_fetch.py --selftest plus a real fetch, install and launch (see Result)'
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

## Result (2026-12-10)
`tools/gemrb_fetch.py` finds a GemRB (`--gemrb`, the per-user folder `paths.user_data_dir()/gemrb/<ver>`, common places) at least `MIN_GEMRB = (0, 9, 5)`, else downloads the official release. GemRB's GitHub releases carry no binaries (`gh api repos/gemrb/gemrb/releases`), so the assets come from SourceForge `Releases/0.9.5/`, pinned by name, size and SHA-256 (Windows zip, both macOS archives; SourceForge's MD5s matched). Version read from the core library's `GemRB core version v<x>` string. `install.py`: `--gemrb` optional, `--no-fetch`, `--gemrb-archive`. Linux: release URL + `--gemrb` hint (follow-up [installer-gemrb-linux-detect](/tasks/installer-gemrb-linux-detect.md)). Docs: [platform-support](/project/platform-support.md) item 1.

Checked:
- `gemrb_fetch.py --selftest` ok; real download into `DS_USER_DIR=build/userdir`: 34082506 bytes, hash verified, unpacked, version 0.9.5 read.
- Older GemRB (fake 0.9.4) in the user folder -> prints the minimum, then fetches; `--gemrb` at 0.9.4 -> exits with the minimum + URL; `--no-fetch` with none -> URL + `--gemrb` hint; tampered archive -> refused with size/hash.
- `install.py --source "<Dark Sun>"` with no `--gemrb`: `gemrb: found 0.9.5 in build/userdir/gemrb/0.9.5`, exit 0, ends `done: ...\build\userdir\gemrb\0.9.5\gemrb.exe -c ...\darksun-ds1.cfg`.
- Launch on that stock 0.9.5 + install (`DS_GEMRB`/`DS_OUT`/`DS_WORK`, `--video hidden`): `area_init` and `talk_click_serf` pass. `pregen_party` fails only on DS2 portraits (`D2P012L`), absent from a DS1-only install: filed [installer-ds1-only-pregen-portraits](/tasks/installer-ds1-only-pregen-portraits.md).
