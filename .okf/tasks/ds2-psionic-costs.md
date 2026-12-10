---
type: task
title: 'DS2 build: psionic power costs without a DS1 install'
description: 'pregens.psi_costs reads the PSP costs from DS1''s DSUN.EXE even for the DS2 game, so install.py --game ds2 needs --ds1; read DS2''s own table (or the DS2 build''s source of costs) so a DS2-only player can install.'
status: draft
task_state: done
parent: installer-ds2
priority: 5
size: S
depends_on: []
touches: [tools/pregens.py, tools/install.py]
tags: [installer, ds2, psionics]
verify: [ds2_new_game, ds2_walk, ds2_door, ds2_exit_d2rg01, ds2_intro]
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

## Result (2026-12-10)
**Result:** DS2's DSUN.EXE holds the psionic costs as 3-byte records (byte 0 not traced, +1 cost, +2 maintenance, 99 = none) at `426F:0000` (file `0x478F0`, header `0x5200`) + 3 x (id - 139); found by searching DS1's 34 costs at every stride 1-79 in DS2's DSUN.EXE and RESOURCE.GFF (one hit, stride 3, 34/34). All 34 cost/maintenance pairs equal DS1's (`psi_costs() == psi_costs('ds2')`). `pregens.psi_costs(game)` reads the game's own exe (`PSI_REC`); `install.py --game ds2` no longer requires `--ds1` (still offered for DS1 portraits); `.okf/gameplay/psionics.md` and the pipeline page updated.
- Check: `install.py --game ds2 --source "<GOG DS2>" --no-fetch` into a fresh `build/inst` work/out with `gamedirs.detect('ds1')` patched to None (DS1 is installed on this PC): exit 0, DS1 path `-no-ds1-` (D1P portraits skipped), DSPSION.2DA costs 18/40/10..., and ds2_new_game, ds2_walk, ds2_door, ds2_exit_d2rg01, ds2_intro PASS with `DS_OUT`/`DS_WORK`/`DS_DS1` pointing at it.
