---
type: task
title: 'DS1 record AC vs DEX: why Cermak''s record 6 shows 6'
description: 'DSUN.EXE uses the record base AC (+0x27) plus equipment; with DEX added, Gerakis 9 -> 8 and K''Ratchek 5 -> 0 fit the captures, but Cermak''s record 6 with DEX 18 would show 2, not 6. Find the rule in DSUN.EXE.'
status: draft
task_state: done
verify: [ds1_record_base_ac, ds1_default_party, monster_stats_ds1]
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

## Result
**Result (agent, 2026-12-11):** DEX is added for every class; records do not "hold" DEX. DSUN.EXE's compute_AC (ovr5 file 0x58dd3, entry stub `0x4e0:0x7f`; VIEW CHARACTER calls it at 0x638dd etc. with flag 0) reads the **character record's base AC +0x27**, adds worn armor (base types with flag 0x80), subtracts gladiator level / 5 (class mask +0x12 bit 0x40; ovr10 entry 1 returns 0 for an inactive dual class), then ovr32 0x7c557 adds the DEX AC table (ovr10 entry 15, `0x508:0x6b`, no class test; skipped only when the caller's flag is set) and spell-effect terms. The `ac` the port used (`monsters.json`, combat record +0x1A) is a stored result: it differs from +0x27 on 19 of 269 records, mostly by DEX (Cermak 300/32002 and Arena Guard 6 = 10 - 4, Gerakis/Legcrusher 9 = 10 - 1, Scar 7 = 10 - 3). Party +0x27 = 10 5 10 10, so Cermak's 6 is 10 - 4 for the same reason.
- `ds1_parsers.parse_monsters` exports `base_ac` (+0x27); `actors.py` builds DS1 CRE AC from it (DS2 keeps `ac`, follow-up ds2-record-base-ac). `extract/ds1/records/monsters.json` re-dumped (only `base_ac` added, checked against the old dump).
- parties.txt: Cermak 10 now follows the rule; Gerakis keeps 9 (10 - 1 DEX = 9, captured 8: the -1 is open, ds1-gerakis-ac-minus-one).
- Scenario `ds1_record_base_ac`: Arena Guard, Scar, Legcrusher in D1RG29 have live AC 6 7 9 = base 10 + DEX once (CRE file AC 10; `harness.py --prove`: main's game 2 4 8 FAIL, this build PASS).
- Docs: character-rules.md (pre-generated parties), actor-conversion.md ("DS1 AC").

