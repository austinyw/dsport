---
type: task
title: 'Release zip: build the player package from the repo'
description: 'A script builds the player release from this repo: the standalone installer, gemrb/ (GUIScripts, override, BAF sources), committed art, the converted CC0 voices, licences and a player README; no .okf, tests or harness.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: [/tasks/installer-standalone-exe.md, /tasks/installer-ds2.md, /tasks/installer-player-defaults.md, /tasks/installer-fetch-gemrb.md]
touches: [tools/release/, README.md]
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
