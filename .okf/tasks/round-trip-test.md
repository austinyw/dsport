---
type: task
title: 'Round-trip test'
description: 'Plaintext-pipeline step 4: extract → compile → decompile/compare round trip.'
status: draft
task_state: done
verify: [ds2_tlk_reserved_labels]
priority: 3
size: M
depends_on: [/tasks/installer-stage-split.md]
touches: [tools/roundtrip.py, tools/plain/baf.py, tools/build_game.py, tests/scenarios, .okf/pipeline]
tags: [pipeline, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Round-trip test

## Goal
Prove the sources fully describe the output.

## Done when
A script reports zero differences for DS1.

## Depends on
- [Stage A/B split and install.py](/tasks/installer-stage-split.md)

## Result (2026-12-08)
`tools/roundtrip.py [--ds2] [--keep]` reports zero differences for DS1 (and DS2). It checks two things:
1. **compile**: Stage B runs again into a fresh `$DS_OUT` (`build/roundtrip`). Every file of the game directory is compared with the current build's, byte for byte (files GemRB writes when it runs are skipped). DS1: 7432/7432 identical. DS2: 7567/7567.
2. **decompile**: every BCS and DLG that Stage B wrote goes back to plaintext and is compiled again. BCS goes through `baf.read_bcs` and `baf.decompile` to BAF, then through `baf.Compiler`. DLG goes through `dsrc.write_d` (strings via a .tra table) to D, then through `dsrc.compile_d` and `write_dlg`. Each must give back the same bytes. DS1: 701 scripts and 1363 dialogs. DS2: 916 and 1735. The 6 files that GemRB's demo copies in unchanged are skipped; their own BCSs do not round-trip, e.g. CAV0END's `"GLOBALcompleted"` with an upper-case scope, which our compiler never writes.
- Mutation check: one byte flipped in the built G0010001.DLG was reported by both steps (`override/g0010001.dlg: content differs`; `DLG bytes differ from offset 0x23c05`), exit 1.
- The first runs found two bugs, both fixed here:
  - `baf.decompile` wrote nested object functions inside out (`Myself(NearestEnemyOf)` for `NearestEnemyOf(Myself)`; DSCOMBAT, DSFLEE). It is only used for reading and diffing, so the game was not affected.
  - **DS2 dialog text loss**: `compile_game` copied the dialog button labels into strrefs 9371/9372 ("End dialog"/"Continue", GUIWORLD) after adding all strings. DS2's TLK (12792 strings) passes 9372, so two DS2 strings were overwritten. In G3300001, 4 states said "Continue" instead of "In the southwest corner of these ruins is our refuse area. ...", and 4 replies said "End dialog" instead of "Nope, not a thing.". Now `Tlk.reserved` keeps 9371/9372 for the labels and every added string skips them; a TLK shorter than that (DS1) is padded to 9400 at the end as before. DS2's TLK is now 12794 strings (no padding), DS1's 9400. Scenario `ds2_tlk_reserved_labels` is proven: main FAIL, this build PASS.
- Gates: DS1 14/14, DS2 13/13.
- Not covered: areas, stores, CREs and art are checked only by step 1, since there is no binary reader to decompile them with.
