---
type: task
title: 'Installer: build every game found, each into its own game folder'
description: 'With no --game, install.py finds which Dark Sun games are present (gamedirs.detect) and builds each one into its own GemRB game folder with its own cfg, saves and shortcut; a game not found is skipped with a note. Replaces the one-install merge (rejected).'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/install.py, tools/shortcut.py, tools/release/README-player.md]
tags: [installer, ds2]
verify: [start_menu, ds2_new_game]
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

## Result
Done 2026-12-11. `install.py` with no `--game` walks `install.GAMES` (slug, title, data source, `build` flag; games 3-8 are a comment row with `build: False` until they exist), detects each game (`gamedirs.detect`, or `--ds1`/`--ds2` as its folder; `--skip <game>` leaves a found one out; `--source` without `--game` is refused), resolves GemRB once, then builds each found game in its own `install.py --game <slug>` process (paths reads its environment at import) and passes the other found game for portraits. A failure prints `FAILED` and the next game is still built; the final line lists built/failed and the exit code is 1 if any failed. `--game X` is unchanged.

**Layout decision:** DS1 does not move to `<out>/ds1/...` config-wise: each game already has its own game folder (`<out>/ds1`, `<out>/ds2`), its own `darksun-<slug>.cfg`, cache, saves and gui (`paths.Layout`), so the games are already separate and no saves need moving.

Evidence (scratch `D:\Downloads\gemrb\gemrb-build\installer-all-games`, GOG DS1 + DS2 detected):
- `install.py --out <s>\out --work <s>\work --shortcut` (`DS_SHORTCUT_DIR=<s>\lnk`): exit 0, `built: ds1, ds2`, `darksun-ds1.cfg` + `darksun-ds2.cfg`, two .lnk files (`Dark Sun - Shattered Lands (GemRB).lnk`, `Dark Sun 2 - Wake of the Ravager (GemRB).lnk`).
- `harness.py --stale-ok start_menu` and `harness.py --stale-ok --ds2 ds2_new_game` with `DS_OUT`/`DS_WORK` on that output: both exit 0 (ship GemRB; with the released 0.9.5 in `DS_GEMRB` the DS2 run hits the known cache-drive pitfall, harness-released-gemrb-cwd).
- `--skip ds2 --stage b`: `Wake of the Ravager: skipped (--skip ds2)`, `built: ds1`, one shortcut, exit 0.
- `--stage b` into an empty work folder: DS1 FAILED, DS2 still attempted and FAILED, `built: none; failed: ds1, ds2`, exit 1.