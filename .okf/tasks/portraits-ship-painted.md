---
type: task
title: 'Portraits: commit the painted DS1 and DS2 portraits and ship them with the installer'
description: 'Commit the painted DS1 and DS2 portraits at game size, make them a build input and a release file, so a fresh clone or a player install shows them instead of the original pixel art.'
status: draft
task_state: done
priority: 10
size: S
depends_on: [/tasks/portraits-local-override.md]
touches: [tools/portraits.py, tools/buildstamp.py, tools/release/make_release.py, tools/release/freeze_installer.py, art/portraits-game/]
verify: [portraits, ui_portrait_column, ds2_ui_portrait_column]
tags: [art, portraits, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T08:30:00Z
---

# Portraits: commit the painted DS1 and DS2 portraits and ship them with the installer

**Opened (user, 2026-12-17):** the user has painted every DS1 and DS2 portrait and asked for this at priority 10.

## Context
- The paintings are in the main checkout's `art/portraits/{ds1,ds2}/`, which is gitignored: 112 of 112 DS1 and 178 of 178 DS2 `PORT` ids (checked 2026-12-17). [portraits-local-override](/tasks/portraits-local-override.md) makes Stage A use them when present, and fall back silently to the pixel art in `GPLDATA.GFF` when not. So only builds on the user's PC show them.
- The originals are about 1 GB (385 MB DS1, 613 MB DS2; mostly 1024 to 2048 px): do not commit those. The game's largest size (L, 3x the `PORT` chunk: 96x96 for DS1, 216x216 or 219x216 for DS2) comes to about 18 MB as PNG (2.2 + 16.2 MB, measured).
- `art/portraits/` also holds the LoRA dataset, DSO images and prompts: none of it ships. The port uses no DSO art.
- `tools/buildstamp.py` `INPUTS` has `art/items3d` and `art/ui3d` but no portraits, so changing one does not make a build stale. `make_release.py` `TOP_DIRS` and `freeze_installer.py` `COPY` have only `art/items3d`.

## Do
- Add a small tool step that writes the L-size PNGs from `art/portraits/{ds1,ds2}` to a committed folder, e.g. `art/portraits-game/{ds1,ds2}/`, and can be rerun when a portrait is replaced.
- `tools/portraits.py`: look in the local originals first, as now, then the committed folder, then `GPLDATA.GFF`. Check that M and S scaled from L look as good as M and S scaled from the original; if not, commit those sizes too.
- Add the committed folder to `buildstamp.INPUTS` and to both release lists.

## Done when
- With the local originals out of reach (`$DS_PORTRAITS` pointing at an empty folder, or a fresh clone), a DS1 and a DS2 build report 112/112 and 178/178 overridden.
- The release archive and the frozen installer contain the committed folder.
- The scenarios in `verify` pass.

**Result (2026-12-18):** done. `art/portraits-game/{ds1,ds2}/` holds the 112 + 178 L-size paintings (`portraits.py --commit-painted` rewrites it; M/S scaled from L match M/S from the originals at PSNR >= 52.7 dB, so only L is committed); `portraits.py` reads local originals, then this folder, then the GFF. With `DS_PORTRAITS` at an empty folder, the DS1 and DS2 builds both log `D1P 112/112 overridden (0 from ...empty-portraits, 112 from ...art/portraits-game/ds1)` and `D2P 178/178` likewise. The folder is in `buildstamp.INPUTS`, `make_release.TOP_DIRS` (290 files tracked, `check_contents` clean) and `freeze_installer.COPY` (copies 112 + 178); full zip/PyInstaller runs not done. Player-visible: the party portrait column shows the paintings on a fresh clone or install (`ui_portrait_column` 4/4 and `ds2_ui_portrait_column` 4/4 pass, `portraits` passes; its shot shows painted faces in the party column). Player-visible expect (verifier fail 1): `portraits` now reads every D1P/D2P L image in the build's override and expects 290 of them, none of them the GFF pixel art (a 3x nearest-neighbour upscale has every 3x3 block one colour; the paintings have none over half flat): `expect ok` x2 on the build; with the 290 L images swapped for `portraits.extract(..., override_root='', game_root=<empty>)` pixel art it reports `expects 1/2`, `expect FAIL every large portrait is a painting`. The committed set alone gives the same game: `portraits.extract` with `DS_PORTRAITS` at an empty folder writes all 870 D1P/D2P L/M/S bmps byte-identical (Get-FileHash) to the build's override made from the local originals.

## Gate

### Gate failure 1 (2026-12-18)

Reason: `session.py gate portraits-ship-painted --missing` exit 1, output in D:\Downloads\gemrb\dsport\work\worker-logs\w4-20261218-005258-gate.log, its end:  hidden attack on the Djinn is a backstab, 4 x2 = 8 (PHB Table 30, thief level 2); at least one of the two expect FAIL (c) no other hit is multiplied: each attack ended his stealth report: D:\Downloads\gemrb\dsport\.claude\worktrees\portraits-ship-painted\build\harness\runs\20261218-005532-thief_stealth_backstab GATE ds2: tools\harness.py --gate portraits-ship-painted --ds2 --gate portraits-ship-painted (ds2): 13 scenario(s): ds2_area_load_screen, ds2_dscombat_draxan, ds2_faction_matrix, ds2_journal, ds2_new_game, ds2_npc_walk, ds2_pc_death, ds2_shake, ds2_spell_conditions, ds2_travel, ds2_ui_portrait_column, ds2_walk, ds2_west_gate PASS (lib) ds2_faction_matrix 0.4s PASS (lib) ds2_pc_death 0.5s PASS (lib) ds2_shake 0.5s PASS ds2_journal 7s PASS ds2_new_game 13s PASS ds2_area_load_screen 16s PASS ds2_npc_walk 17s PASS ds2_dscombat_draxan 29s PASS ds2_spell_conditions 21s PASS ds2_travel 17s PASS ds2_ui_portrait_column 15s PASS ds2_walk 15s PASS ds2_west_gate 13s 13/13 passed in 59s (-j4, 3 lib) video: 10 dummy (no window), 0 hidden desktop gate receipt: D:\Downloads\gemrb\dsport\.claude\worktrees\portraits-ship-painted\build\receipt-ds2.json GATE portraits-ship-painted: failed: ds1

Fixed (2026-12-18): the two DS1 failures (`backstab_immune_monster`, `thief_stealth_backstab`) were not this task's: main's `baseline-regression-2026-12-17-1` (2fd12f2f) moved both scenarios to the 1d2 fist. Merged main (board regenerated), rebuilt DS1: `backstab_immune_monster` 7/7, `thief_stealth_backstab` 8/8, `portraits` PASS.

## Verifier

### Verifier fail 1 (2026-12-18)

Reasons: The code and the Done-when items hold up when I run them myself. With `DS_PORTRAITS` pointing at an empty folder, the DS1 build reports 112/112 and the DS2 build 178/178, all from art/portraits-game. The release staging and the installer copy both contain all 290 files, and the three verify scenarios pass. What players see change is never checked by a scenario: on a fresh clone or a player install, the party column shows painted faces instead of the pixel art. `portraits` only takes a screenshot (0 expects), and the two portrait-column scenarios check layout, selection, HP text and the inventory opening, so all three would still pass if the portraits fell back to the GFF pixel art. To fix this, add an expect that fails on pixel art. Two options: an expect in `portraits` (or the column scenarios) that the loaded portrait matches the committed art/portraits-game image rather than the pixel art; or a py step that compares the built D1P001L/D2P001L.bmp against a 3x nearest-neighbour upscale of the PORT chunk. Either must run with the local originals out of reach (`DS_PORTRAITS` set to an empty folder), so the scenario proves the committed set is what ships.

- check-done-when: pass - I rebuilt both games with `DS_PORTRAITS` pointing at an empty folder, staged the release and installer copies, and ran all three verify scenarios: the DS1 and DS2 logs (build/verifier-ds1.log, verifier-ds2.log) show `D1P 112/112 overridden (0 from ...verifier-empty-portraits\ds1, 112 from ...art\portraits-game\ds1)` and `D2P 178/178` likewise (DS1 exit 0, DS2 Stage B rerun exit 0); `make_release.stage` put 290 files (112+178) in the release folder with `check_contents` []; `freeze_installer.copy_sources` copied 112 + 178; and `portraits` PASS, `ui_portrait_column` PASS 4/4, `ds2_ui_portrait_column` PASS 4/4.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so the branch adds or changes no scenario.
- check-behavior: fail - Players on a fresh clone or a player install now see painted faces in the party column instead of the GFF pixel art (my shots of both games' runs show the paintings), but no expect checks that: `portraits` has 0 expects (screenshot only), and `ui_portrait_column` / `ds2_ui_portrait_column` check the column's layout, PC selection, HP text and the inventory opening, so all three would still pass if `portraits.py` fell back to the pixel art.
- check-loosened: n/a - The branch has no diff under tests/ and `receipt.py --loosened` found nothing, so no existing expect, wait or timeout was touched.
- check-todo-delta: n/a - This is not a translator task: the diff touches only portraits.py, buildstamp.py, the two release tools, art/portraits-game and docs.
- check-followups: n/a - `git diff main...HEAD --name-status -- .okf/tasks/` lists only index.md (regenerated) and this task's own file, so no new tasks were filed.

Fixed (2026-12-18): `portraits` gained a py step and two expects (290 L portraits; 0 of them pixel art); it passes on the build and fails (`expects 1/2`) with pixel art swapped in. The scenario cannot pick the build's `DS_PORTRAITS`, so the committed-only proof is the byte-identical check in the Result.
