---
type: task
title: 'DS1-only install: pre-generated parties lose their DS2 portraits'
description: 'An install.py run without --ds2 has no D2P*.bmp portraits, yet the DS1 pregen parties use them (party 3 Arren: D2P012), so those PCs get no portrait sprite.'
status: draft
task_state: done
parent: installer-fetch-gemrb
priority: 4
size: S
depends_on: []
touches: [tools/pregens.py, gemrb/pregens/parties.txt, tests/scenarios/pregen_party.json]
verify: [pregen_party, ds1_default_party]
tags: [installer, portraits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T06:00:00Z
---

# DS1-only install: pregen parties lose their DS2 portraits

**Found (installer-fetch-gemrb, 2026-12-10):** `install.py --source "<Dark Sun>"` (no `--ds2`) on the fetched stock GemRB 0.9.5, then `harness.py pregen_party` with `DS_OUT`/`DS_WORK` pointing at that install: `AssertionError: (1, 'D2P012L')`. `build/inst` holds no `D2P012*` file (0 found), while the dev build has `build/.next/ds2/override/D2P012L.bmp`. `area_init` and `talk_click_serf` pass on the same install.

**Justification:** a player who owns only DS1 picks a pre-generated party and sees blank portraits for its DS2-portrait members.

## Do
- Decide the fallback: a DS1 portrait per pregen when DS2 is not given (e.g. a `portrait_ds1` column in `parties.txt`), or say in `install.py` that those parties need `--ds2`.
- Make `pregen_party` (or a variant) check the DS1-only case.

## Result
Result (2026-12-10): fallback faces instead of requiring `--ds2`. Each parties.txt member with a D2P `portrait` now has a `portrait_ds1` (D1Pnnn, same sex, picked by eye from a contact sheet of the DS1 set, no repeat inside a party): Lyra 058, Pipa 102, Arren 039, Tessaly 054, Mira 031, Pell 062, Hrona 063, Gerakis 078, Cilla 054. `pregens.portrait()` (called by `compile`) writes it when the override has no `<portrait>L.bmp`, and stops the build on a D2P face without a `portrait_ds1` or on any face missing from the override. `pregen_party` checks whichever case the install is: the D2P faces when `D2P012L` exists, else D1P039 054 067 031. No install.py change needed.

Checks:
- Dev build (`build_game.py ab`, DS2 present): `pregen_party` PASS 12/12, prints `portraits from DS2`.
- DS1-only build (`DS_DS2` = a missing folder, `DS_WORK`/`DS_OUT` in `build/w1`, `build/inst`; log `portraits: D2P skipped, no GPLDATA.GFF`): `pregen_party` PASS 12/12, prints `portraits from DS1 (no DS2 install)` + `pregen party ok`; `ds1_default_party` PASS 14/14. The only new log line, `'D2P012L.bmp' not found`, is the scenario's own probe. Dev GemRB rather than the fetched stock 0.9.5 (not present now): the change is data only.
