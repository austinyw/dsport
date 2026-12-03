---
type: task
title: 'DS2 dialogs through the GPL 256/245 loop are TOO BIG'
description: 'G2560001 and 87 script dialogs of region 37 run into a loop (GPL 256@0x38d via 245@0x511..0x680) that branches each pass; the dialog builder stops at MAX_NEST and leaves them untranslated.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [ds2, translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T01:00:00Z
---

# DS2 dialogs through the GPL 256/245 loop are TOO BIG

## Goal
The talk dialog G2560001 and region 37's script-started dialogs (S245*, S246*, chunk 246 @0x5e/@0x7e, ...) translate instead of ending as TOO BIG.

## Context
- Found in [ds2-script-translation-stall](/tasks/ds2-script-translation-stall.md); see "Nesting budget" in [Translator internals](/translation/translator-internals.md).
- The path runs 256@0x38d (function at 893: `IF RANGE(gname[5], name(-562)) < 900`, then REQUEST 11/10 over a 4x3 cell block), calls 245 (returns to 256@1200), 245@0x511..0x680 (Attack(Player1), SetDialog("G2560001"), DestroySelf of DS433/434/467), and comes back to 256@0x38d with the same stack ((256,184),(245,1669)). Each pass adds ~10 actions and a runtime branch, so the memo never converges and `MAX_STEPS` (per nested `_run`) never fires.
- Scratch timing script pattern (untracked): `region.Game(paths.DS2_DATA)`, `rgn2area.convert` per region, `items.converted_ids` stubbed to `{}`, `driver.Ctx`, then `bafbuild.translate_inits(ctx, [0x37], ...)`; a `DialogBuilder._run` wrapper printing (chunk, addr, stack, len(actions)) at `nest >= MAX_NEST - 12` shows the cycle.

## Approach
Find what closes the cycle (a WHILE/JUMP back edge, or a CALL that re-enters 256@893) and treat it like a skipped loop ("Dialog calls" in translator internals): end the dialog path there and move the loop into the host's script, or cut it at the repeated (chunk, addr, stack) the way `MAX_STEPS` does.

## Done when
G2560001 and the region 37 script dialogs build (no "a loop nests over 1000 runs" TOO BIG line), DS1 sources stay identical, and a full DS2 translation stays near its 10 minutes.
