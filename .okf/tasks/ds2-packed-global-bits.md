---
type: task
title: 'DS2 multi-bit and variable masks on globals (gnum[85] & 7, gnum[92] packed, gnum[131] & lnum[0])'
description: 'Translate the DS2 global bit tests and sets that are not a single constant bit: small counters packed in low bits, two-bit patterns, and masks held in a local.'
status: draft
task_state: open
priority: 6
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py]
tags: [ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:10:00Z
---

# DS2 multi-bit and variable masks on globals

## Goal
`core._bit_test` / `core.bit_set_actions` ([ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md)) translate only a constant mask tested for any/none set (or `== k` for one bit) and `v |= k` / `v &= ~k`. The DS2 build (2026-12-03) still leaves these as "assumed true" / "not expressible":
- `(gnum[85] & 7) < 6` (GPL 183, MAS51 `< 5`): a counter in the low 3 bits; `(gnum[85] & 16512) == 16384` (MAS50): one bit set, another clear.
- `gnum[92] = gnum[92] | lnum[1]` with `lnum[1] = (gnum[92] & 7) * 64` (34 each), `lnum[0] = gnum[92] & 7`: a packed field copied to higher bits.
- `(gnum[131] & lnum[0])` / `(gnum[130] & lnum[0])` tests (26 each): a mask in a local.
- `(gnum[82] & 3) == 1` (12).

## Approach
- `(v & k) == c` with constant k, c: split into one `BitCheck` / `!BitCheck` per bit of k (bits set in c → BitCheck, else !BitCheck).
- `(v & k) < c` for low-bit counters: enumerate the values 0..c-1 as OR of the per-bit patterns, or keep the field in a separate global when every writer is translatable.
- A local mask (`lnum[0]`) known per block (constant propagation) reduces to the constant case; otherwise cut by value.
- Field bits (`('special', 39).25 & 2`) are actor/object fields, not globals: out of scope here.

## Done when
The four patterns above no longer appear as "assumed true" / "not expressible" in a DS2 build, a scenario shows one of them, and `harness.py --all` passes.
