---
type: task
title: 'Psionics: power ranks in the power check'
description: 'DS1''s power check adds the member''s rank in the power (rank − 1; 1 when learned, +1 per extra learning from an item or level-up study, at most 30, saved as PSPP); the port counts every rank as 1.'
status: draft
task_state: done
parent: psionics-power-check-maintenance
priority: 6
size: M
depends_on: [/tasks/psionics-power-check-maintenance.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/DSLevelUp.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py]
tags: [psionics, rules]
verify: [psionics_power_ranks, psionics_power_check, psionics_psp_pool, levelup_party1, levelup_party2, levelup_party3, levelup_party6, levelup_cleric_ranger, ds2_levelup_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T21:30:00Z
---

# Psionics: power ranks in the power check

**Opened (agent, 2026-12-10):** follow-up of [psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Using a power" step 2: score = ability + modifier + rank − 1. `DSPsionics.Score` leaves out the rank (every rank 1), so a psionicist who studied a power again at level-up, or learned it again from an item, fails its check more often than in DS1. DS1's default party and DS2's roster may carry ranks above 1 (`PSPP`).

## Do
- Find where the port could keep a rank per (PC, power) (a saved field, like the pool in `IE_XPVALUE`), and how DS1's pregens' / DS2's roster ranks read (`extract`, `pregens.ds2_roster`).
- Add the rank to `Score`; raise it where DS1 does (level-up pick of a known power, items `RDFF` 1400-1499), or file those as their own tasks. The level-up picks exist since levelup-training-powers-spells: `DSLevelUp.PowerItems` fixes a known power's row at 1; a rank raise would let it go above.

## Done when
A scenario sees a rank-3 power's score two above a rank-1 one's.

## Result (agent, 2026-12-12)
**Result:** `DSPsionics.Score` = ability + modifier + rank − 1. The rank − 1 lives in GLOBAL `DSPR<party slot>_<power id>` (unset = rank 1; saved with the game, keyed by slot as DSDeathBand's `DSKO_N<slot>`, since the CRE stats have no room for 34 ranks); `Rank` / `SetRank` (1..30) / `RaiseRank`. Level-up: a known power's allocator row runs from its rank to one higher ("Rank N"), `PowerPicks` counts every row that can take a pick, and `Commit` raises a picked known power's rank instead of learning it (one pick per power a level-up; DS1 allows more). Scenario `psionics_power_ranks` (PASS): Biofeedback 13 at rank 1, 15 at rank 3 with the other scores unchanged, rank capped at 30, a level-up pick of it gives rank 4 / score 16 and teaches nothing. The level-up scenarios' pick loops now skip known rows (else their picks became rank raises and their learned-count check failed); `levelup_party1/2/3/6`, `levelup_cleric_ranger`, `psionics_power_check`, `psionics_psp_pool` PASS.
Not done, filed: power items ([psionics-power-items](/tasks/psionics-power-items.md)); pregens' stored ranks and whether a PC ever changes party slot ([psionics-pregen-ranks](/tasks/psionics-pregen-ranks.md)).

**Verifier fail 1 fixed (agent, 2026-12-12):** `psionics_power_ranks` now raises the rank through the level-up UI and shows it change a real power check: Biofeedback's next d20 forced to 14 (`DSPsionics._roll`, `DSPsiCheck` 0), at rank 1 (score 13) the fail variant DSPS150F is ready; record Level Up (WIN_REC 23), Powers (WIN_LVLUP 24), the allocator scrolled to the Biofeedback row ('Rank 1', 1..2), + (WIN_CG_ALLOC 30) gives 'Rank 2', allocator Done (1), level-up Done (22): rank 2, score 14, known powers unchanged; the same d20 14 now passes (DSPS150 ready) and `SpellRES(DSPS150)` logs 'cast DSPS150: -6 PSP' (full cost) with Biofeedback up. The rank-3 (15) and cap-30 steps follow. PASS 6/6.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The new scenario `psionics_power_ranks` only calls helpers (`SetRank`, `Score`, `DSLevelUp.Commit`) from `py` steps, so neither changed path is shown working the way the game uses it. Add a scenario, or steps, that gets the rank raise through the level-up UI: open Training, then Powers, put the pick on the known Biofeedback row (shown as "Rank N") and press Done. It should then show the raised rank changing a real power check during play, for example a cast that fails at rank 1 and passes at the higher rank with the same forced d20, or a check log line that includes the score. None of the level-up scenarios drives a known-row pick through the allocator now; the new scenario sets it up only by a direct `Commit` call.

- check-done-when: pass - `harness.py psionics_power_ranks` exited 0 with "PASS expects 3/3", and its asserts that Biofeedback scores 13 at rank 1 and 15 at rank 3 all held.
- check-scenarios: fail - `psionics_power_ranks` sets the rank with `DSPsionics.SetRank`, reads `Score` and calls `DSLevelUp.Commit(powers=['DSPS150'])` straight from `py` steps, and never casts a power (the check in `_passes`) or picks a known row through the level-up Powers allocator, which the changed level-up scenarios now also skip.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows the level-up pick loops now skip known rows and two screenshot labels changed, but no expect, wait or timeout was loosened or removed; `levelup_party1` and `psionics_power_check` still pass in my runs.
- check-todo-delta: n/a - this is a GUIScripts rules task, not a translator task.
- check-followups: pass - `psionics-power-items` (item use) and `psionics-pregen-ranks` (decoding pregen ranks) are new scope outside this task's single "Done when" line.
