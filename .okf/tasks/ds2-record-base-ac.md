---
type: task
title: 'DS2 creature AC: combat record AC byte vs the character record base AC'
description: 'DS1 creatures now build from the character record base AC (+0x27) because the combat record AC byte holds DEX on 19 records. Check whether DS2 combat record +18 also stores a computed AC that differs from its character record base, and switch DS2 if so.'
status: draft
task_state: proposed
parent: ds1-pc-record-ac-dex
priority: 7
size: S
touches: [tools/vendor/ds1_parsers.py, tools/actors.py]
tags: [ds2, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 creature AC source

**Opened (agent, 2026-12-11):** found by [ds1-pc-record-ac-dex](/tasks/ds1-pc-record-ac-dex.md).

## Finding
In DS1, DSUN.EXE's compute_AC reads the character record's base AC (+0x27) and adds armor and DEX itself; the combat record's AC byte (+0x1A, `monsters.json` `ac`) is a stored result that differs on 19 of 269 records, usually by DEX (Cermak 6 = 10 - 4). `actors.py` now uses `base_ac` for DS1 and still `ac` (combat record +18) for DS2, whose parser (`parse_ds2_monsters`) exports no base AC. opends object-formats.md says the DS2 +18 equals the character record base for the drakes, but nobody compared all 352 records.

## Do
- Find DS2's base-AC field in the character record (DS2 compute_AC, the twin of DS1 ovr5 0x58dd3) and compare it with +18 over every OBJEX record.
- If they differ by DEX (or armor) on some records, export `base_ac` from `parse_ds2_monsters` and drop the DS2 fallback; add a scenario on one changed creature.

## Justification
Same double-DEX risk as DS1 for every DS2 creature whose record stores a computed AC.
