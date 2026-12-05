---
type: task
title: 'DS2 spells: read the event and 0d0 durations, Fire Shield and Prismatic Spray in DS2.EXE'
description: 'ds2-spell-effects guessed a few durations and effects the catalogue does not give; read them in DS2 DSUN.EXE.'
status: draft
task_state: proposed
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
