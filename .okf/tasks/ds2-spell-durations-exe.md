---
type: task
title: 'DS2 spells: read the event and 0d0 durations, Fire Shield and Prismatic Spray in DS2.EXE'
description: 'ds2-spell-effects guessed a few durations and effects the catalogue does not give; read them in DS2 DSUN.EXE.'
status: draft
task_state: done
verify_none: comments in DS2_SPELLS and a spells.py --selftest check only, no SPL or game data change
parent: ds2-spell-effects
priority: 7
size: M
depends_on: [/tasks/ds2-spell-effects.md]
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 spells: read the guessed durations and effects in DS2.EXE

**Opened (agent, 2026-12-05):** follow-up of [ds2-spell-effects](/tasks/ds2-spell-effects.md).

## Goal
Replace the guesses in `tools/spells.py` `DS2_SPELLS` with what DS2's DSUN.EXE does.

## Context (the guesses)
- "0d0 rounds" conditions: Channel Stench 131 (No Attacks) and Heat Exhaustion 152 (Cursed) last one round (`MIN_ROUND`); the Heat Exhaustion text says "until the target is healed".
- "event" durations: Armor 1 (1 hour, DS: until hit), Invisibility 18 (1 hour, until it attacks).
- "indefinite" (Charmed, Cannot Move from Web): `FIGHT` = 30 rounds; DS ends them with the fight.
- Cursed's modifiers come from the spell texts (-2, -4), Level Drain's two levels from 2e, Symbol durations are the dice averages.
- Fire Shield's text: attackers take the damage they deal (not ported; DS1 halves fire and cold, which is ported).
- Prismatic Spray: a random colour per target in the text; ported as condition 70 Petrified plus 1d4.
- DS2's condition name table is at DSUN.EXE `0x41B0B` (code 5 first); its handler table is not found yet.

## Done when
Each guess above is read in DS2.EXE (or the guess is written down as kept, with why) and `spells.py --selftest` checks one of them.

## Result
**Done (agent, 2026-12-06):** every guess read in DS2.EXE: duration ovr24+0x1E81, add ovr24+0x166F/0x16F6 (−9999 no timer, < 0 charges, ≥ 0 a timer, no zero check), round step ovr4+0xC90 (clock += 60, then due timers fire). Armor = 8+L charges, Invisibility 1 charge (op 20 ends on attacking: the same), Charm/Web/Feeblemind no timer (`FIGHT` kept), Channel Stench / Heat Exhaustion 0 = to the round's end (`MIN_ROUND` kept), Fire Shield's return read at file 0x5D1D1 (port: [ds2-fire-shield-return](/tasks/ds2-fire-shield-return.md)), Prismatic Spray 0 / Wall L turns vs the port's permanent stone ([ds2-petrified-duration](/tasks/ds2-petrified-duration.md)); Cursed −2/−4 and averaged Symbol dice kept (handlers not found; the exe rolls the dice). `spells.py --selftest` checks `ds2_duration` for 7 spells and 4 exe code sites. Details: "DS2 durations in DS2.EXE" in `.okf/gameplay/creature-spell-sets.md`. Comments only in `DS2_SPELLS`: no SPL changes.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: ds2-spell-durations-exe: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds2-spell-durations-exe has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `spells.py --selftest` exits 0 ("ok (36 DS1, 57 DS2 spells)") and checks 7 durations and 4 exe sites, all present in my own read of DSUN.EXE; guesses not read in the exe are written down as kept, with why.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty; the change is comments plus a self-test, with no SPL change.
- check-loosened: n/a - no file under tests/ changed on this branch.
- check-todo-delta: n/a - not a translator task: no tools/ds1_*/ds2_* or script patch files changed, only tools/spells.py comments and its self-test.
- check-followups: pass - ds2-fire-shield-return (port the melee return) and ds2-petrified-duration (trace condition 70's handler) are new work, which this task's "Done when" allows by keeping a guess with a reason.
