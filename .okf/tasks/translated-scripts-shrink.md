---
type: task
title: 'Before release: refactor the translated scripts to be smaller'
description: 'Go through the BAF/BCS and dialogs the translator emits for DS1 and DS2 and make them smaller (fewer repeated blocks, shared helpers, tighter conditions) without changing behaviour. One of the last optimisations before release.'
status: draft
task_state: open
priority: 9
size: L
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tools/translate/actions.py, tools/translate/dlgbuild.py]
tags: [translation, ds1, ds2, size, release]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T12:00:00Z
---

# Before release: refactor the translated scripts to be smaller

**Opened (user, 2026-12-07):** one of the final optimisation passes before release, so it waits until the translation gaps are closed; P9 on purpose.

## Context
- Earlier size work fixed the worst cases only: [area-script-size](/tasks/area-script-size.md) (D1RG2A.BCS 2.77 MB) and [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) (DS438.BCS 60 MB of repeated clone allegiance lines).
- Size costs load time (GemRB parses a BCS byte by byte on area entry) and per-tick evaluation time.

## Do
1. Measure: the size of every emitted BCS and DLG for DS1 and DS2, largest first, and what makes up each of the big ones (repeated blocks, unrolled IFs, mirror globals, per-copy duplicates).
2. Change the emitters in `tools/translate`, not the output: shared blocks, fewer unrolled branches, conditions folded where GemRB can evaluate them directly.
3. Re-measure after each change.

## Done when
A before/after size table for both games is recorded here, the total is clearly smaller, and `harness.py --all` and `harness.py --all --ds2` pass with no new failures.
