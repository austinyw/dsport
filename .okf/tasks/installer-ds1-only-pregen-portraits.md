---
type: task
title: 'DS1-only install: pre-generated parties lose their DS2 portraits'
description: 'An install.py run without --ds2 has no D2P*.bmp portraits, yet the DS1 pregen parties use them (party 3 Arren: D2P012), so those PCs get no portrait sprite.'
status: draft
task_state: proposed
parent: installer-fetch-gemrb
priority: 4
size: S
depends_on: []
touches: [tools/pregens.py, tools/install.py]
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
