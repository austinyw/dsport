---
type: task
title: 'Death: DS1 knocks a PC out at 0 HP and kills at -10; the port kills at 0'
description: 'DS1: 0 HP = unconscious (dying), -10 or less = dead, and damage of HP + 10 or more kills outright. GemRB (BG2) kills at 0 HP. The user decides which way the port goes; then build it.'
status: draft
task_state: done
priority: 3
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/GUIScripts/darksun, gemrb/baf, tools/dsdeath.py, tests/scenarios/death_unconscious_band.json, tests/scenarios/ds2_death_party_of_one.json]
verify: [death_unconscious_band, ds2_death_party_of_one]
tags: [rules, death, ds1, user-decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Death: DS1 knocks a PC out at 0 HP and kills at -10; the port kills at 0

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p15: "If the hit points reach 0, the character falls unconscious. If the hit points reach -10 or less, the character dies."
- opends `combat-flow.md` section 7 (`apply_damage`, DS1 file 0x5859a): HP floors at 0; `amount >= hp + 10` -> dead (status 5), `amount >= hp` -> dying (status 3).
- Not decoded: how a dying PC comes back (healing, end of combat, rest) and whether a dying PC bleeds.

## Question for the user
The policy says DS numbers where DS1 has them, and also "at least as deadly as DS1". DS1's band is softer than the port's death at 0. Choose: DS1's band (unconscious at 0, dead at -10 or from one big hit), or keep BG2's death at 0.

## GemRB route (if DS)
GemRB has no dying state for BG2-style games. Options: a permanent MinHP 1 effect plus a helpless state at 1 HP, removed when the overkill reaches 10; or an upstream option. Scenario: a PC hit to 0 falls unconscious and gets up when healed; one hit 10 past 0 dies.

## Decision (user, 2026-12-06)
Follow DS1: a PC at 0 HP is knocked out (unconscious, skips its turns), and dies at -10 HP. Build that (and decide in the task how HP between 0 and -9 recovers, e.g. healing brings them back); BG2's death at 0 goes.

## Result
Done 2026-12-07, both games (DS2 shares the GUIScripts).

How it works:
- PCs keep `IE_MINHITPOINTS` 1, so no hit takes a PC below 1 HP.
- Per-slot scripts `DSDEATH<n>.baf` (`tools/dsdeath.py`) record the full damage of a hit that leaves the PC at
  1 HP. `LastDamage` is not clamped by MinHP.
- `DSDeathBand.py` works out the PC's real HP from that:
  - 0 to -9 HP: knocked out (`State:Helpless`, source `DSKO`, net HP in `DSKO_N<n>`), bleeding 1 HP per round.
  - Healing to above 0 HP wakes the PC with the net HP.
  - -10 HP, or a single hit of HP + 10, kills (`Death`).
- How a PC recovers between 0 and -9 HP: healing brings it back, and the AD&D 2e bleed keeps a party knocked
  out entirely from soft-locking.

Bugs fixed on resume:
- The bleed counted 90 "ticks" per round, but `GetGameTime()` returns seconds, so it bled once every 90 s.
- One script with `InPartySlot(Myself,k)` crashed GemRB in DS2 for a party of one. `InPartySlot` dereferences a
  null `GetPC` (gemrb-facts), so it is now one script per slot.

Evidence:
- `death_unconscious_band` (DS1): 8/8, covering knockout, bleed, waking up and the -10 kill.
- `ds2_death_party_of_one` (DS2): 4/4 on the crash case.
- Both proved: main's game FAIL, this build PASS.
- Full suites on the final code: DS1 164/164, DS2 29/29, quarantined 4/4.
- Gates: DS1 15/15, DS2 13/13.
