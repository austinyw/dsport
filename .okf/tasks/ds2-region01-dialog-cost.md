---
type: task
title: 'DS2 region 01 scripts take 6.5 minutes (script-started dialogs)'
description: 'translate_inits for DS2 region 01 takes 390 s of the ~10 min full DS2 translation: about 24 script dialogs of GPL 46/47 at ~9 s each, many hitting MAX_STATES before a retry passes.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/driver.py]
tags: [ds2, translation, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T01:00:00Z
---

# DS2 region 01 scripts take 6.5 minutes (script-started dialogs)

## Goal
Result (2026-12-03): region 01 `translate_inits` 533 s -> 92 s (DS1 336 -> 177 s), output byte-identical (GC off while dialogs build, formula caches).
DS2 region 01's script translation costs well under its current 390 s (all other DS2 regions take under 70 s; DS1's full translation takes ~350 s).

## Context
- Measured in [ds2-script-translation-stall](/tasks/ds2-script-translation-stall.md) (2026-12-03).
- The time is in dialogs the region's scripts start: G0460001 (talk) and S046xxxx / S047xxxx (GPL 46 @0x1, 0x14a, 0x2a3, 0x448, 0x4b4, 0x4da, 0x546, 0x5bc, 0x612, 0x984, 0x1d5b, 0x1dc0; GPL 47 @0x71, 0x298): ~35,000-60,000 runs, ~175,000-335,000 memo copies and 1,000-1,500 states each, 7-10 s per try; several hit `MAX_STATES` (1500) on the first try and pass on the second.
- Many start at different offsets of the same chunk and reach the same states: the builds may share most of their work.
- Since [dialog-merge-alts-everywhere](/tasks/dialog-merge-alts-everywhere.md) (2026-12-03) all DS2 talk dialogs translate in 184 s with G0460001 at 17 MB; re-measure region 01 (talk and scripts) before working on this.

## Approach
Profile one (e.g. S0465BEF) with cProfile; check whether the dialogs from one chunk could share a memo or be merged, or whether the first try could start at a lower widen when a sibling already needed it.

## Done when
Region 01's `translate_inits` takes under ~2 minutes with the same dialogs built, and DS1 sources stay identical.

## Progress (2026-12-03, checkpointed on request; not finished)
- Re-measured region 01 on main (`build/try_r01.py` is a worktree scratch file, gone after finish) (scratch `build/try_r01.py <out> 01`, in this worktree): talk dialogs 55 s, `translate_inits` **533 s** (worse than the 390 s above). 24 dialogs from GPL 46/47 take 8-25 s per try; G0460001, S047BCA0, S04677D8, S046B1C9 fail the first try (MAX_STATES).
- cProfile of S0465BEF (52 s profiled): `merge_alts` → `core.unsat` → `cnf`/`norm` was 37 s; 288,838 `unsat` calls on only 2,291 distinct formulas.
- Change 1 (verified): `core._cached` / `_FORMULA_CACHE` (bounded, cleared at 200k entries, keyed by `repr(f)`) for `unsat` and a new `cnf_ok` that `merge_alts` uses instead of try/except `cnf`. Region 01: talk 55 → 24 s, `translate_inits` 533 → **248 s**; all region 01 `.d`/`.baf` output byte-identical to the baseline (`git diff --no-index` of the two output folders).
- Change 2 (in the commit, **not yet verified for identical output**): `simplify` caches `and`/`or` nodes by repr (body moved to `_simplify`); `merge_alts` computes each cond's repr once (has_random + unsat key). Profiled S0465BEF 18 → 15 s.
- Not worth it: set-based `norm` (clauses are tiny; no gain, reverted). Reusing one build for dialogs whose bodies match (S0465BEF / S04630CD differ only in the outer call frame, ~9 such pairs) is not provably safe: `reads_reg_from`, the recursion check (`stack.index`) and `fold_menu` read every stack frame, and `dialog_call` / `shop_action` depend on the dialog name.

## Progress (2026-12-03, second session)
Every step checked with a full region 01 run diffed against the baseline output (`git diff --no-index`): all byte-identical.
- Change 2 verified: `translate_inits` 248 → 215 s.
- Cyclic GC: GC off ran a build ~18% faster. The builds made ~170k function↔cell cycles each (recursive local `walk` helpers in `clobber_registers`, `accum_effects`, `reads_reg_from`, `_kills_register`); those are now module-level or `del`ed. The cycles were not the main cost, though: the GC kept re-walking the build's growing live heap. `driver.drain` now keeps the GC off while the queue drains (GC off per build only moved the work to the first pass after it). 215 → 182 s; peak 437 MB.
- `core.formula_text`: repr cached by identity (entry pins the object), and a fresh `('and'|'or', [parts])` builds its text from the parts' cached texts (checked equal to `repr` on 3.6M calls). Slower than plain repr while the GC was on (pinned objects), faster without it. `var_name` formatted all six names per call: now only the asked one, `lru_cache`d. 182 → 130 s.
- `to_triggers` cached by formula text (with `None` and `Untranslatable` results): `write_dialog` converted the same conditions ~410k times. 130 → **92 s**; peak 570 MB.
- DS1 check: all regions' `translate_regions` + `translate_inits` with the merge-base tools (exported with `git archive`) vs this branch: the `.d`/`.baf`/TODO output was identical except REQUEST-name comments, which the exported tree lacked because `paths.REF` (`requests.toml`) did not resolve there. DS1 regions 56 → 31 s, inits 336 → 177 s. No harness run needed.
- After merging main (unsat-global-values changed `unsat`; the caches kept): region 01 vs main's tools: 558 → 94 s, output identical (same REQUEST-name caveat).
- Not done (not needed): skipping the widen=3 try when a sibling needed widen=1 (would change output), and sharing builds between dialogs with equal bodies (see above).
