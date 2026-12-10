---
type: task
title: 'Release zip: build the player package from the repo'
description: 'A script builds the player release from this repo: the standalone installer, gemrb/ (GUIScripts, override, BAF sources), committed art, the converted CC0 voices, licences and a player README; no .okf, tests or harness.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/installer-standalone-exe.md, /tasks/installer-ds2.md, /tasks/installer-player-defaults.md, /tasks/installer-fetch-gemrb.md]
touches: [tools/release/, README.md, .okf/pipeline/plaintext-sources-pipeline.md]
verify_none: 'release packaging only (tools/release/make_release.py, docs); no game, build input or scenario change; proven by an install of DS1 and DS2 from the unzipped release and start_menu + ds2_new_game on that output'
tags: [release, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T15:00:00Z
---

# Release zip: build the player package from the repo

**Opened (user, 2026-12-10)**, from the install plan: one repo; a release is a zip built from it, not a second repo.

## Do
- `tools/release/make_release.py <version>`: one zip per platform with the frozen installer, `gemrb/` (GUIScripts, override, BAF and other sources Stage B compiles), committed art (sprite BAMs once final), the female voice clips converted from Cici Fyre's CC0 pack (so players need no zip in `extract/voices/`), `COPYING`, `LICENSES/`, the CC-BY credits, and a player README (what to own, how to run, where saves live).
- Excluded: `.okf/`, `tests/`, the harness, `work/`, `extract/`, `ref/`, any Dark Sun data.
- Version and a manifest (file list + hashes) in the zip; the README's licence section stays the source of truth.
- Check: unzip on a clean account, run the installer, play both games' start.

## Done when
`make_release.py` produces the zip, and a clean-account run from it installs and starts DS1 and DS2.

**Result (2026-12-10)**: `tools/release/make_release.py <version>` freezes the installer and writes `build/release/dsport-<version>-<platform>.zip`: install.exe + _internal, git-tracked gemrb/ (GUIScripts, override, baf, baf_ds2, pregens, sprite3d.json), LICENSES/, COPYING, 75 of 155 tracked tool files (import closure of install.py; no harness, session, workers, kb, tests or .okf), a player README.md (tools/release/README-player.md + README.md's Licensing section), VERSION and MANIFEST.txt. `0.1.0-test` on Windows: 256 files, 28.7 MB, MANIFEST hashes 255/255 match, check_contents clean. Unzipped into a fresh folder and run with Python/venv/uv off PATH, `DS_USER_DIR` fresh, `--gemrb` = released 0.9.5 (ship-install): `install.exe --game ds2` exit 0 and `install.exe` (DS1) exit 0; on that output `harness.py --stale-ok start_menu` PASS and `--ds2 ds2_new_game` PASS 4/4 (`--stale-ok`: the dev harness compares the checkout's tools with the release's pruned set).
- Voices: not in the zip, per the user's decision in [installer-voice-pack](/tasks/installer-voice-pack.md) (the Do line above predates it); the install warns "no female PC voices" until that task lands.
- Not done here: a run on an account/PC that never had Python and a real playthrough of both starts by a person: that is [installer-frozen-clean-account](/tasks/installer-frozen-clean-account.md), now to be run with this zip. Committed sprite art: none tracked yet; gemrb/ ships whole, so it comes in once committed. Linux/macOS zips: run the script there ([multi-platform-builds](/tasks/multi-platform-builds.md)).
