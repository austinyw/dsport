---
type: task
title: 'Drop redundant !RandomNum checks from exclusive reply cases'
description: 'exclusive_alts adds !RandomNum(n,j) for every earlier case, even next to RandomNum(n,k) with the same n, which already implies them; pruning them shrinks the .d files.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/core.py]
tags: [translator, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Drop redundant !RandomNum checks from exclusive reply cases

## Goal
Random reply cases carry only the conditions they need: `RandomNum(8,5)` alone, not also `!RandomNum(8,1)` .. `!RandomNum(8,4)`.

Result: `core._fold_ranges` reads `RandomNum(n,k)` as the fact `roll mod n == k` (key n), so same-n negations drop and same-n conflicts become False; `!RandomNum` 22379 -> 7966, dialogs 109.37 -> 108.82 MB, no TOO BIG, 125/125 scenarios pass (`reply_random_outcome` included).

## Context
`exclusive_alts` (tools/translate/dlgbuild.py, task [dialog-reply-random-outcome](/tasks/dialog-reply-random-outcome.md)) adds the negation of each earlier random case. With the same n, `RandomNum(n,k)` already rules out every other `RandomNum(n,j)` (one roll per pass), so `C.simplify` could drop those negations, and a conjunction holding `RandomNum(n,j)` and `RandomNum(n,k)` (j ≠ k) is false. The change grew the `.d` files 109 → 111 MB; S186EB32's 8-way case has 7 negations.

## Approach
Teach `core.simplify` (or `exclusive_alts`) about same-n RandomNum literals. Different n stay as they are (`n` and `m` read the same roll, `value % n` vs `value % m`, so they are correlated, but not exclusive in general).

## Done when
Same dialogs offer the same replies (scenario `reply_random_outcome` passes), `.d` size shrinks, no TOO BIG.

## Depends on
- None
