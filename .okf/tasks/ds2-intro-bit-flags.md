---
type: task
title: 'DS2 first-visit bit flags (gnum[23] & mask)'
description: 'Translate DS2 bit tests and sets on a global (gnum[23] & 256 == 0, gnum[23] |= 256) so the first-visit Dregoth line plays once and the random INTR39-41 line afterwards.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-transition-line-computed.md]
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py]
tags: [audio, ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:00:00Z
---

# DS2 first-visit bit flags (gnum[23] & mask)

## Goal
DS2 exits pick their transition line with a first-visit flag: `IF (gnum[23] & 256) == 0` sets `gnum[23] |= 256` and plays a fixed line (GPL 310: INTR8, GPL 15: INTR35, GPL 269: INTR13, GPL 163@0x2f2: INTR21), else a random one (`RAND(2) + 39`). The translator cannot express either half today: the condition is "comparison ((gnum[23] & 256) == 0); assumed true" and the set is "assignment not expressible", so only the first-visit line survives and it plays on every exit (seen in the scratch DS2 run, `S3101D45.d`).

**Result (2026-12-03):** done. In a DS2 build every `gnum[23]` bit test and set is translated (no "assumed true" left); GPL 310 (D2RG34 stair, dialog S3101D45) shows `!BitCheck("GN023","GLOBAL",256)` + `BitGlobal(...,256,2)` + INTR8, else INTR39-41. Scenario `ds2_intr_first_visit` passes (first exit INTR8 and the bit set, second exit INTR39). Multi-bit masks filed as [ds2-packed-global-bits](/tasks/ds2-packed-global-bits.md). `harness.py --all` 126/126; `--all --ds2` 10/12, the two failures are the known [ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md) (ds2_allegiance, exit 0xC0000005) and [ds2-relic-xp-award](/tasks/ds2-relic-xp-award.md) (ds2_journal_end trace mismatch, 28/28 expects).

## Context
- [ds2-transition-line-computed](/tasks/ds2-transition-line-computed.md): the RAND branch itself now splits into one `PlaySoundNotRanged` per line.
- GemRB has `BitCheck(S:Name,I:Value)` / `BitSet` style triggers and actions (`GlobalBOR`, `GlobalBAND`); bafbuild already emits `BitCheck` for its own atoms (`bafbuild.py`, the "one block per atom" helper).
- Other DS2 `gnum[k]` masks (`gnum[85] |= 32` in GPL 163) are the same shape.

## Approach
Map `(gnum[k] & m) == 0` / `!= 0` / `> 0` with a single-bit constant m to `!BitCheck` / `BitCheck`, and `gnum[k] = gnum[k] | m` / `& ~m` to `GlobalBOR` / `GlobalBAND`. Check that DS1 has no regressions (DS1 uses the same expressions; compare against a baseline build of the same commit).

## Done when
The DS2 scratch run shows the GPL 310/15/269/163 exits playing the first-visit line once and INTR39-41 afterwards, with no "assumed true" for those bit tests; `harness.py --all` passes.

## Progress (agent, 2026-12-03, from ds2-teleport-regions)
The translator half is in: `core._bit_test` maps `(v & k) > 0 / != 0 / == 0` (and `== k` for one bit) to `BitCheck`, and `core.bit_set_actions` maps `v = v | k` / `v = v &~ k` to `BitGlobal(name,"GLOBAL",k,2|4)` (GemRB OR/NAND; action 409). Left: check the GPL 310/15/269/163 exits in a DS2 build (first-visit line once, INTR39-41 afterwards) and a scenario.
