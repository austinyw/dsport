---
type: task
title: 'DS2: music on the start menu'
description: 'The DS2 start menu is silent: the darksun Start.py loads theme.mus, which only the DS1 build writes; DS2 has ds2title.mus (CD track 02) for it.'
status: draft
task_state: done
verify: [ds2_start_menu_music]
parent: installer-launchers-real-check
priority: 2
size: S
depends_on: []
touches: [tools/ds2music.py, tools/build_ds2.py]
tags: [ds2, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T20:00:00Z
---

# DS2: music on the start menu

**From the user's launcher check (2026-12-12, Windows):** "Dark Sun 2 has no music on the entry screen." The install's `ds2\GemRB.log`: `[MUSImporter/ERROR]: Didn't find playlist '...\ds2\music\theme.mus'.` The DS2 install's `music\` holds `ds2title.mus` and the other `ds2*` playlists but no `theme.mus`; `gui-ds2\GUIScripts\darksun\Start.py:64` calls `GemRB.LoadMusicPL("theme.mus")` (DS1's install has `theme.mus` + `THEME\`).

**Why:** `ds2music.py` writes `ds2title` (track 02, song 1, the music after the startup cinematic) meant for the start menu ([ds2-music-area-wiring](/tasks/ds2-music-area-wiring.md)), but nothing plays it.

## Do
- Have the DS2 build provide `theme.mus` as the title playlist (same entries as `ds2title`, PLName `DS2`), so the shared Start.py needs no per-game branch; or, if `ds2title` must stay its own name, the GUIScript picks it for DS2. Prefer the data-only fix.
- Check the other `Theme.mus` caller (`GUIWORLD.py:128`) does the right thing for DS2 too.

## Done when
A DS2 scenario at the start menu shows the theme playlist loaded (no `Didn't find playlist` for it; a music-playing check if the harness has one), proven failing on main's build; DS1 unchanged.

**Result (2026-12-12):** done. `tools/ds2music.py` also writes `theme.mus` (ds2title's entries, PLName DS2; not a songlist.2da row, selftest checks it), so the shared darksun Start.py plays DS2 track 02 on the menu with no per-game branch. `GUIWORLD.py`'s `Theme.mus` is the IWD1-only death window, nothing to do. `harness.py --prove ds2_start_menu_music --ds2`: main FAIL (`Didn't find playlist ...theme.mus`, no `Playing DS2/DS2T02`), this build PASS 2/2. DS1 build untouched (DS1 writes its own theme.mus).
