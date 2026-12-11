---
type: task
title: 'Installer: build every game found, each into its own game folder'
description: 'With no --game, install.py finds which Dark Sun games are present (gamedirs.detect) and builds each one into its own GemRB game folder with its own cfg, saves and shortcut; a game not found is skipped with a note. Replaces the one-install merge (rejected).'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/shortcut.py, tools/release/README-player.md]
tags: [installer, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T01:00:00Z
---

# Installer: build every game found, each into its own game folder

**Opened (user, 2026-12-11):** the goal is 8 games (DS1, DS2, then the six of `2e pdfs/adventure-series.md`). One install holding all of them needs hacks ([game-select-one-install](/tasks/game-select-one-install.md), rejected), so each game stays a separate game: "during install, the script should check for which games are present and then build a directory for each game".

## Today
`install.py --game ds1|ds2` builds one game per run (default ds1); both can share `--work`/`--out` (DS1 at `<out>` with `darksun-ds1.cfg`, `saves`; DS2 at `<out>/ds2` with `darksun-ds2.cfg`, `saves-ds2`, `cache-ds2`, `gui-ds2`). `gamedirs.detect(game)` already finds each game's GOG or Steam copy ([installer-ds2](/tasks/installer-ds2.md), [installer-player-defaults](/tasks/installer-player-defaults.md)).

## Do
- No `--game` (a player's run): call `gamedirs.detect` for every known game, print which were found and which not, and build each found one in turn (verify, Stage A, Stage B). `--game X` still builds only X; `--source` and friends apply to it.
- One folder per game under the per-user folder, each self-contained: its cfg, override, cache, gui, saves. Decide whether DS1 moves from `<out>` to `<out>/ds1` for symmetry; if it does, carry existing saves over on a re-run (saves are never lost).
- One desktop / Start-menu shortcut per game built, named after the game.
- A failure in one game is reported and the next game is still built; the exit code says whether any failed.
- Keep the list of games in one table (slug, title, detect function, build steps) so games 3-8 add a row. Games 3-8 are new designs; whether they need a DS1/DS2 copy as their data source is decided when they exist. Note that in the table, don't build for it.
- `README-player.md`: what is built when both, one or neither game is found.

## Done when
On this PC (both games detected), `install.py --out <scratch> --work <scratch>` with no `--game` builds both games into separate folders with two cfgs and two shortcuts (with `--shortcut`), each launches through `harness.py` to its start area, and a run with one game's detection forced off builds only the other and says so.
