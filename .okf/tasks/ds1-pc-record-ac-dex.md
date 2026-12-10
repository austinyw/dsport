---
type: task
title: 'DS1 record AC vs DEX: why Cermak''s record 6 shows 6'
description: 'DSUN.EXE uses the record base AC (+0x27) plus equipment; with DEX added, Gerakis 9 -> 8 and K''Ratchek 5 -> 0 fit the captures, but Cermak''s record 6 with DEX 18 would show 2, not 6. Find the rule in DSUN.EXE.'
status: draft
task_state: proposed
parent: ds1-default-party-ac
priority: 7
size: S
touches: [gemrb/pregens/parties.txt, tools/actors.py]
tags: [ds1, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 record AC vs DEX

**Opened (agent, 2026-12-10):** found by [ds1-default-party-ac](/tasks/ds1-default-party-ac.md).

## Finding
SEGOBJEX party records 32000-32003 store base AC 9 5 6 10 (DEX 15 21 18 21); the captures show 8 0 6 4 (Cilla also wears a Chest Armor -1). Record AC less DEX (`dexmod.2da`, from DSUN.EXE's table) fits Gerakis, K'Ratchek and Cilla, but Cermak (human, dual gladiator 3 -> preserver 1) would be 6 - 4 = 2. The port gives him base 10 for now (10 - 4 = 6, as captured).

## Why it matters
`actors.py` uses the record AC for every DS1 monster with DEX added at run time (dex-ac-table). If some records already hold DEX (as Cermak's seems to), those creatures get DEX twice in the port.

## Do
- In DSUN.EXE (`compute_AC`, ref/opends combat-flow.md; the VIEW CHARACTER AC), find whether DEX is added for every class, only when the record lacks it, or whether a dual class (or the gladiator history) changes it.
- If records can hold DEX, find which ones and compensate in `actors.py` / `parties.txt`.

## Justification
Combat AC fidelity for monsters and NPC joiners built from records; only one data point (Cermak) contradicts the rule now in use.
