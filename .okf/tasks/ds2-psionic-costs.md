---
type: task
title: 'DS2 build: psionic power costs without a DS1 install'
description: 'pregens.psi_costs reads the PSP costs from DS1''s DSUN.EXE even for the DS2 game, so install.py --game ds2 needs --ds1; read DS2''s own table (or the DS2 build''s source of costs) so a DS2-only player can install.'
status: draft
task_state: proposed
parent: installer-ds2
priority: 5
size: S
depends_on: []
touches: [tools/pregens.py, tools/install.py]
tags: [installer, ds2, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# DS2 build: psionic power costs without a DS1 install

**Proposed (agent, 2026-12-10)** from [installer-ds2](/tasks/installer-ds2.md).

## Now
`compile_game(paths.DS2)` -> `pregens.compile` -> `psi_costs()` opens `creature_spells.exe_path()`, which is DS1's DSUN.EXE (`PSI_REC_SEG` table, 8-byte records for powers 139-172). A clean `install.py --game ds2` without `--ds1` failed there (`FileNotFoundError ... -no-ds1-\DSUN.EXE`), so install.py now requires `--ds1` for DS2's Stage B. DS2's DSUN.EXE does not hold the same 272 bytes, nor the 10 first cost/maintenance pairs at an 8-byte stride (searched 2026-12-10).

## Do
- Find DS2's power cost table in DS2's DSUN.EXE (segtab as in `dscombat.py`'s DS2 SpellWeights; `ref/opends` spell catalogue for DS2), and have `psi_costs(game)` read DS2's for the DS2 game.
- If DS2's costs differ from DS1's, note it in `.okf/gameplay/psionics.md`; coordinate with [ds2-psionics](/tasks/ds2-psionics.md).
- Drop the `--ds1` requirement from `install.py --game ds2` (keep it optional for DS1 portraits).

## Done when
`install.py --game ds2 --source <DS2>` with no DS1 install builds a game that passes the DS2 smoke scenarios.

## Justification
A player who owns only Dark Sun 2 cannot install the DS2 port today.
