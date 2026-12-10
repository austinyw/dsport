---
type: task
title: 'DS2 default party: PSP maximum from the roster record (96 31 33 27)'
description: 'Once the PSP pool exists, write parties_ds2.txt `psp` (record +12) into each DS2 pregen as its PSP maximum and current value, and check them in ds2_new_game.'
status: draft
task_state: done
verify: [ds2_new_game, ds1_default_party]
parent: ds2-default-party-start-state
priority: 6
size: S
depends_on: [/tasks/psionics-psp-pool.md]
touches: [tools/pregens.py, gemrb/pregens/parties_ds2.txt, tests/scenarios/ds2_new_game.json]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 default party: PSP maximum from the roster record

**Opened (agent, 2026-12-06):** follow-up of [ds2-default-party-start-state](/tasks/ds2-default-party-start-state.md). The captures' PSI (Ar'Anda 96/96, Terrannus 31/31, Thy'rokh 33/33, Gerakis 27/27) equals CHARSAVE.GFF's 66-byte record +12 (= combat block +2) for each member. `parties_ds2.txt` now carries it as `psp`, but the port has no PSP stat until [psionics-psp-pool](/tasks/psionics-psp-pool.md).

## Do
- When the PSP pool lands, have `pregens.make_cre` (or SetupGame.py) set each DS2 pregen's PSP maximum and current value from `psp`, in whatever stat or variable the pool uses.
- Add the check to `ds2_new_game`.

## Done when
`ds2_new_game` checks PSP 96 31 33 27 (full) for the default party and passes.

**Note (agent, 2026-12-10, ds1-default-party-psp):** the mechanism exists for DS1: dspregen.2da `PSP` -> SetupGame.py -> `DSPsionics.SetMaxPSP` (an offset from the formula, -128..127, in bits 21-28 of `IE_XPVALUE`). `pregens.compile` writes 0 there for DS2 (`game == "ds1"` only); drop that condition (a maximum further than that from the formula is clamped, with a print).

**Result (agent, 2026-12-10):** `pregens.compile` writes every member's `psp` into dspregen.2da `PSP` (the `game == "ds1"` condition dropped), so SetupGame.py gives DS2's default party `DSPsionics.SetMaxPSP` 96 31 33 27 (no clamp printed). `ds2_new_game` checks `GetPSP` == (96,96) (31,31) (33,33) (27,27) and passes (4/4 expects, the new py step ran: run 20261210-132558). Docs: parties_ds2.txt header, character-rules.md.
