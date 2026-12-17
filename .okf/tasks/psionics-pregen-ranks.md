---
type: task
title: 'Psionics: pregens'' stored power ranks'
description: 'DS1''s default party and DS2''s roster may hold power ranks above 1 (DS1 saves them as PSPP; DS2 PSST bytes are 2 or 3); the port starts every pregen at rank 1. Decode them and set DSPsionics.SetRank from SetupGame.'
status: draft
task_state: done
parent: psionics-power-ranks
priority: 7
size: M
depends_on: [/tasks/psionics-power-ranks.md]
touches: [tools/pregens.py, gemrb/GUIScripts/darksun/SetupGame.py]
tags: [psionics, pregens]
verify_none: 'findings only (docs); no game file, tool or scenario changes: every pregen is rank 1, so parties.txt, dspregen.2da and SetupGame.py stay as they are'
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

## Result
**Result (2026-12-12): all 1, nothing to set.** There is no `PSPP`: the rank is the `PSST` byte. DS1 keeps it in bits 3-7 (`byte >> 3 & 0x1F`, get-rank at DS1 `DSUN.EXE` file 0x5C9E7, learn at 0x5D075), DS2 in bits 1-7 with bit 0 = kept up (`byte >> 1 & 0x7F`, DS2 file 0x61573, raise at 0x61AD0). DS1's factory CHARSAVE PSST 15-19 and the 19 members of `Dark Sun 2/d1save/CHARSAVE.GFF` hold only `00`/`08` (rank 1), and DS1's game-start routine (0x66CF1, called per member at 0x6654C) re-learns every power at rank 1 anyway. DS2's roster CHAR 34-43 holds only `02`/`03` (rank 1; Bzz'klkd'ng's `03` = kept up, he is in no port party). Only the joinable NPCs Anathea (CHAR 30) and the NPC Ar'Anda (CHAR 50) hold ranks 2-3, and no NPC joins the party in the port. So no `ranks` key; the finding and evidence are in [psionics](/gameplay/psionics.md) "Stored ranks" and the data-formats PSST note. Slot check: no script joins or leaves the party and DS2's roster is picked only at a new game, but GemRB's opcode 134 petrification (Prismatic Spray / Wall) runs `LeaveParty` and shifts later slots: proposed [psionics-rank-slot-shift](/tasks/psionics-rank-slot-shift.md).
