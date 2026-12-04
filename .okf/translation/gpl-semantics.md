---
type: lesson
title: "GPL semantics"
description: "Hard-won rules about GPL control flow, randomness and path explosion that the translator must respect."
status: draft
tags: [gpl, lessons, control-flow, random]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §4 lessons (removed; content moved here)"
---

# GPL semantics

Keep these; each was learned from a bug. Format notes: [Dark Sun data formats](/reference/dark-sun-data-formats.md). Where they are applied: [Translator internals](/translation/translator-internals.md).

## Control flow
- **Locals (lflag/lnum/lbignum/lstr) start at 0 on every call**: they are per-script stack state, not save state (ref/opends `gpl-disasm/scripts/global-state-sweep.py`). DS1 confirms it: freed Semyon (319) shares chunk 5 with the tied prisoner (318) and must not see the prisoner's lflag 7/27 (user play-test, 2026-11-24). Handlers rely on it (lflag 26 is set only by 319's entry, to hide "I'll free you!").
- `IF T` jumps to T when accum is 0. **T is often the ELSE opcode itself; landing there means "enter the else body"** (`Else` jumps only when the IF branch ran). Handled by `false_target()`.
- `ORELSE T` skips the remaining cases if one matched.
- Calls inside an `ACCUM <=` expression (GIVE, SEARCH, RANGE, …) execute when the ACCUM statement runs; the IF only tests the result.
- **DS1 cross-region party TELEPORT ends the handler** (2026-12-03, [ds1-party-teleport-ends-handler](/tasks/ds1-party-teleport-ends-handler.md)): in DS1 `DSUN.EXE`, `TELEPORT(32766, region, x, y, 0)` (`043D:1EAE` -> `7372:0857`) calls `gpl_disk_change_region` (`7155:1487`) when `region != [0x117c]`, which calls `region_enter_scripts` (`039D:0000`) -> `gpl_run(region, 0, MAS)` (`043D:0001`). Because `gpl_run` is non-reentrant and overwrites the single global GPL VM state (`3781:`) and code buffer (`3781:0255`) with `MAS <region>`, the calling handler never resumes. Same-region party TELEPORTs place members via `7372:06DF` without changing region and return normally. `actions.ends_handler` ends the translated path in `dlgbuild` and `bafbuild` after a DS1 cross-region party TELEPORT (fixing GPL 60@0x09bb's sewer prompt falling through to a second TELEPORT).

## Randomness
- `RAND n` = 0..n inclusive → `RandomNum(n+1,k+1)`. The last value of an exhaustive switch is unconditional.
- IE `RandomNum` **re-rolls per evaluation**, so express a switch by ordering (cases carry `RandomNum`, the default has none). Never AND-chain negated RandomNums.
- A player reply can't branch randomly: collapse it to one case and record a TODO.

## Path explosion
- Asked-once flags create 2^n environments, so widening is mandatory (3 variants per location).
- The DLG evaluation order (actions run after the next state's triggers) is why the static environment exists and why widening must keep pending writes ([Dialog evaluation order](/engine/dialog-evaluation-order.md)).
