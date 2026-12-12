---
type: task
title: 'Psionics: pregens'' stored power ranks'
description: 'DS1''s default party and DS2''s roster may hold power ranks above 1 (DS1 saves them as PSPP; DS2 PSST bytes are 2 or 3); the port starts every pregen at rank 1. Decode them and set DSPsionics.SetRank from SetupGame.'
status: draft
task_state: proposed
parent: psionics-power-ranks
priority: 7
size: M
depends_on: [/tasks/psionics-power-ranks.md]
touches: [tools/pregens.py, gemrb/GUIScripts/darksun/SetupGame.py]
tags: [psionics, pregens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Psionics: pregens' stored power ranks

**Opened (agent, 2026-12-12):** follow-up of [psionics-power-ranks](/tasks/psionics-power-ranks.md).

## Why
psionics-power-ranks added ranks (GLOBAL `DSPR<party slot>_<power id>` = rank − 1, `DSPsionics.SetRank`), but every pregen starts at rank 1. [DS1 psionics](/gameplay/psionics.md) step 2 says a rank is saved as `PSPP`; the saves' chunks (`CHARSAVE` = `CHAR`, `PSIN`, `PSST`, `SPST`, ...) have no PSPP, and `PSST` holds one byte per power (DS1 8 for known; DS2's roster 2 or 3, `pregens.ds2_roster`). Whether either byte is the rank is not known. Not decoded in the parent task (it would have needed the DSUN.EXE save code).

## Do
- Find where DSUN.EXE / DS2.EXE keep a member's rank (the PSST byte, or a field of the character record) and read DS1's default party's (SEGOBJEX records 32000-32003) and DS2's roster ranks.
- If any is above 1: a `ranks` key in parties.txt / parties_ds2.txt → dspregen.2da → SetupGame.py `DSPsionics.SetRank`.
- The rank is keyed by party slot (as DSDeathBand's `DSKO_N<slot>`): check whether a PC ever changes slot in the port (a member leaving, DS2's roster swap) and move its ranks if so.

## Done when
The finding (ranks or "all 1") is in psionics.md with its evidence; any rank above 1 shows in `ds1_default_party` / `ds2_new_game`.
