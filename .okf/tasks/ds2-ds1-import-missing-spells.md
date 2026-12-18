---
type: task
title: 'DS2 build: the DS1 wizard spells DS2 shares but does not build yet'
description: 'An imported DS1 preserver loses known spells DS2 has (Color Spray, Enlarge, Shield, ...) because the DS2 build writes no SPL for them.'
status: draft
task_state: proposed
parent: ds2-import-ds1-party
priority: 6
size: M
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# DS2 build: SPLs for the DS1 spells DS2 shares

**Opened (agent, 2026-12-17)** by [ds2-import-ds1-party](/tasks/ds2-import-ds1-party.md): `DSImportParty` maps a DS1 spell to the DS2 spell of the same name (`dsd1spel.2da`), but the DS2 build writes `DSSPnnn.SPL` only for the spells in `spells.DS2_SPELLS`. The DS1 build has SPLs that DS2 then lacks: DS1 5 Color Spray, 6 Enlarge, 10 Shield, 19 Melf's Acid Arrow, 20 Mirror Image, 27 Dispel Magic, 32 Hold Undead, 46 Ice Storm (DS2 44 exists), 48, 51, 53 Stoneskin and others (compare `build/ds1/override/DSSP*.SPL` with `build/ds2/override`). `GemRB.LearnSpell` returns 2 (LSR_INVALID) for those and the import logs them as lost (scenario `ds2_import_party`: Cilla's Shield).

**Justification:** a DS1 preserver carried into DS2 should keep the spells both games have; CHARTRAN keeps them.

## Do
- Give DS2 the SPLs of every wizard and priest spell in `ds1import.SPELLS`' targets (DS2 SPIN ids), from DS2's own data where it differs.
- Extend `ds2_import_party` so Cilla keeps Shield.
