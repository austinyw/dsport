---
type: task
title: 'Teleports to destinations set before a dialog'
description: 'TELEPORT(32766, gnum[120], gnum[121], gnum[122]) in script dialogs: the destination is set as constants just before the dialog starts. The castle (D1RG1C/1D) is entered this way.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/driver.py, tools/translate/bafbuild.py, tests/scenarios/castle_gate.json]
tags: [translator, dialogs, travel]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T12:00:00Z
---

# Teleports to destinations set before a dialog

## Goal
Translate the 12 "teleport with computed/unknown destination" TODOs whose destination is constant on every path, so `tools/reach.py` reaches D1RG1C/1D.

Result (2026-11-27): script dialogs are seeded with the TELEPORT-argument values their start site set (see [Translator internals](/translation/translator-internals.md), "Script dialog seeds"); 5 TODOs resolved (21 → 16; the rest are object/party-position destinations), reach.py 32/32 areas, scenario `castle_gate` passes.

## Context
Found closing [READORDERS conditions](/tasks/readorders-conditions.md): the castle is not entered through the portcullis plot's order tests. The D1RG1E gate box handler GPL 195@0x03d8 sets `gnum[120..122] = 29, 50, 93` (region 0x1D, cell 50,93; @0x03c5 sets 31, 25, 8 for another box), then `CALL_LOCAL(@03f6)`, which opens a script dialog (S1951BDA, S1955D84) whose last step is `TELEPORT(32766, gnum[120], gnum[121], gnum[122], 0)` @0x0679. The dialog's static seed doesn't carry the caller's constants, so the TELEPORT stays a TODO. Read [Dialog translation](/translation/dialog-translation.md) and [Translator internals](/translation/translator-internals.md) (dialog calls, seeds).

## Approach
Seed a script dialog with the static values its starting handler set (per start site; dialogs started from two sites with different values need a copy each or a runtime test of the globals, e.g. `Global("GN120","GLOBAL",29)` per destination). The globals are written as SetGlobal anyway, so a per-destination transition guarded by `Global("GN120",...)` works without copies.

## Done when
The castle areas are reachable in `tools/reach.py`; a scenario walks the D1RG1E gate and lands in D1RG1D.
