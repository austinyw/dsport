---
type: task
title: 'Check the starting party and its spells against the DS1 captures'
description: 'The user captured the original DS1 default party (Gerakis, K''Ratchek, Cermak, Cilla): inventory, VIEW CHARACTER and USE spell lists. Compare the port''s pregen party value by value and fix or file every difference.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: []
touches: [tests/scenarios/, tools/rules.py, tools/actors.py]
tags: [ds1, chargen, fidelity]
verify: [ds1_default_party, pregen_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Starting party vs the DS1 captures

**Opened (agent, 2026-12-04):** the user took DOSBox captures of the original DS1 party ([DS1 screen captures](/reference/ds1-captures.md), `ref/captures/ds1-gog-2026-12-04/`).

## Do
- Read the values off captures 009-016 (STR/DEX/CON/INT/WIS/CHR, race, sex, alignment, classes and levels, EXP and next, HP, PSI, AC, weapon and damage dice) and 017-019 (Cilla's level-1 mage and cleric spells, K'Ratchek's psionic powers). Write them into a scenario as expects (one table per PC), not into the task: the scenario is the record.
- Run it on the port's new game with the default party; fix differences in our data (`parties` / pregen sources, `rules.py`) or file a task for each that needs work.
- Captures 020/021 show the DS1 options panel (sound, music, GAME DIFFICULTY): link them from [options-menu-display](/tasks/options-menu-display.md) as the layout to follow.

## Done when
A scenario checks every captured value for the four PCs and passes, or each remaining difference has its own task.

## Result (agent, 2026-12-06)
- The port had no DS1 default party: its picker offered only the five made-up parties (ds1-party-chargen). DS1's party is in SEGOBJEX.GFF records 32000-32003 (`extract/ds1/records/monsters.json`), and every stored value matches the VIEW CHARACTER captures 013-016: STR DEX CON INT WIS CHR, race, sex, alignment, classes and levels, EXP, HP. Note: capture 015 is Cilla and 016 is Cermak (the index says 009-012 / 013-016 are Gerakis, K'Ratchek, Cermak, Cilla; the VIEW CHARACTER order is Gerakis, K'Ratchek, Cilla, Cermak).
- Added as party 6 "Default Party" in `gemrb/pregens/parties.txt` (appended so the 15 scenarios that use `"party": 1` keep theirs), with the DS2 stored keys (`levels` `xp` `hp` `saves` `thac0`) and the captured weapons (club, long sword, chatkcha, sling, quarterstaff). `tools/pregens.py`: a stored dual may still be below its old level (Cermak, preserver 1 / gladiator 3), the gladiator old class maps to the fighter key, stored members skip DSUN.EXE's creation race grid (Cilla, an elf preserver/druid/thief, is not offered by it) and may know no powers.
- Scenario `ds1_default_party` checks names, the six abilities, sex, alignment, EXP, HP, races, classes and levels (Cermak's inactive old class by IE_CLASS/IE_LEVEL: GemRB's `Class()` reads MAGE), the records' saves and THAC0, STR damage +12/+7 (as DS1's damage lines), the gear and the wielded weapon. `pregen_party` now expects 6 parties / 24 members.
- Remaining differences, each its own proposed task: AC 10 vs DS1's 8 0 6 4 (ds1-default-party-ac), PSP (ds1-default-party-psp), attacks per round: GemRB resets a PC's APR from wspatck, so the CRE byte cannot carry Gerakis's 1.5x (ds1-pc-attacks-per-round), spells and powers seen only as icons (ds1-default-party-powers-spells), thri-kreen natural attacks (ds1-thrikreen-pc-natural-attacks), the long sword's -1 damage (ds1-long-sword-material-damage), the dual-from-gladiator kit (ds1-dual-from-gladiator), and which party Start game opens on (ds1-default-party-new-game-pick, a user decision).
- Captures 020/021 were already linked from [options-menu-display](/tasks/options-menu-display.md).
